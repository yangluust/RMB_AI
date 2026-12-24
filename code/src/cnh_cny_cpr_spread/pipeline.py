import csv
from datetime import date, datetime, timezone
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import openpyxl
import yaml

from cpr_deviation.pipeline import (
    POSITIVE_RATE_COLUMNS,
    RAW_COLUMNS,
    load_bloomberg_consensus_workbook,
)

MODEL_NAMES = ("base", "asym_l")
ALIGNED_REQUIRED_COLUMNS = ("Date", "usdcnh_t173", "usdcny_t173", "log_cnh_over_cny")


class CheckFailed(Exception):
    def __init__(self, *, message):
        self.message = message
        super().__init__(message)


def stop_unless(*, check, message):
    if not check:
        raise CheckFailed(message=message)


def _parse_iso_date(*, value, field_name):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError as exc:
            raise CheckFailed(message=f"{field_name} is not a valid ISO date: {value}") from exc
    raise CheckFailed(message=f"{field_name} has invalid date type: {type(value).__name__}")


def _to_optional_float(*, value, field_name):
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise CheckFailed(message=f"{field_name} cannot be boolean")
    try:
        numeric = float(value)
    except (TypeError, ValueError) as exc:
        raise CheckFailed(message=f"{field_name} is not numeric: {value}") from exc
    if math.isnan(numeric) or math.isinf(numeric):
        return None
    return numeric


def _file_sha256(*, path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _resolve_path(*, base_directory, raw_path):
    candidate = Path(raw_path)
    if candidate.is_absolute():
        return candidate
    return (Path(base_directory) / candidate).resolve()


def _normal_two_sided_p(*, z):
    if z is None or math.isnan(z) or math.isinf(z):
        return None
    return float(math.erfc(abs(z) / math.sqrt(2.0)))


def _chi2_df2_p(*, stat):
    if stat is None or math.isnan(stat) or stat < 0.0:
        return None
    return float(math.exp(-0.5 * stat))


def _read_pillar_workbook(*, path):
    workbook = openpyxl.load_workbook(filename=path, read_only=True, data_only=True)
    try:
        sheet = workbook.active
        iterator = sheet.iter_rows(values_only=True)
        header = next(iterator, None)
        stop_unless(check=header is not None, message="pillar workbook is empty")
        header_names = [str(col) if col is not None else "" for col in header]
        missing = [col for col in RAW_COLUMNS if col not in header_names]
        stop_unless(check=not missing, message=f"missing required pillar columns: {missing}")
        col_index = {col: header_names.index(col) for col in RAW_COLUMNS}
        rows = []
        for raw_row in iterator:
            if all(cell is None for cell in raw_row):
                continue
            record = {}
            for col in RAW_COLUMNS:
                cell = raw_row[col_index[col]]
                if col == "Date":
                    record[col] = _parse_iso_date(value=cell, field_name="Date")
                else:
                    record[col] = _to_optional_float(value=cell, field_name=col)
            rows.append(record)
        return rows
    finally:
        workbook.close()


def _read_aligned_cny_cnh_csv(*, path):
    rows_by_date = {}
    previous_date = None
    with Path(path).open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        stop_unless(check=reader.fieldnames is not None, message="aligned CNY-CNH CSV is empty")
        missing = [col for col in ALIGNED_REQUIRED_COLUMNS if col not in reader.fieldnames]
        stop_unless(check=not missing, message=f"missing required aligned CSV columns: {missing}")
        for raw_row in reader:
            d = _parse_iso_date(value=raw_row["Date"], field_name="aligned.Date")
            stop_unless(check=d not in rows_by_date, message=f"duplicate aligned CSV date: {d}")
            if previous_date is not None:
                stop_unless(
                    check=previous_date < d,
                    message=f"aligned CSV dates are not strictly increasing at {d}",
                )
            previous_date = d
            cnh = _to_optional_float(value=raw_row["usdcnh_t173"], field_name="usdcnh_t173")
            cny = _to_optional_float(value=raw_row["usdcny_t173"], field_name="usdcny_t173")
            log_sp = _to_optional_float(
                value=raw_row["log_cnh_over_cny"],
                field_name="log_cnh_over_cny",
            )
            if cnh is not None:
                stop_unless(check=cnh > 0.0, message=f"non-positive usdcnh_t173 on {d}: {cnh}")
            if cny is not None:
                stop_unless(check=cny > 0.0, message=f"non-positive usdcny_t173 on {d}: {cny}")
            rows_by_date[d] = {
                "usdcnh_t173": cnh,
                "usdcny_t173": cny,
                "log_cnh_over_cny": log_sp,
            }
    stop_unless(check=len(rows_by_date) > 0, message="aligned CNY-CNH CSV contains no rows")
    return rows_by_date


def within_segment_lag1_autocorr(*, values, seg_ids):
    vals = np.asarray(values, dtype=float)
    segs = np.asarray(seg_ids)
    stop_unless(check=len(vals) == len(segs), message="values and seg_ids length mismatch")
    xs = []
    ys = []
    for seg in np.unique(segs):
        idx = np.where(segs == seg)[0]
        if len(idx) < 2:
            continue
        seg_vals = vals[idx]
        for k in range(1, len(seg_vals)):
            if not (math.isnan(seg_vals[k - 1]) or math.isnan(seg_vals[k])):
                xs.append(float(seg_vals[k - 1]))
                ys.append(float(seg_vals[k]))
    m_pairs = len(xs)
    if m_pairs < 3:
        return {"rho1": None, "n_pairs": m_pairs}
    x = np.asarray(xs, dtype=float)
    y = np.asarray(ys, dtype=float)
    x_c = x - float(np.mean(x))
    y_c = y - float(np.mean(y))
    denom = math.sqrt(float(np.dot(x_c, x_c)) * float(np.dot(y_c, y_c)))
    if denom == 0.0:
        return {"rho1": None, "n_pairs": m_pairs}
    return {"rho1": float(np.dot(x_c, y_c) / denom), "n_pairs": m_pairs}


def ols_within_segment_hac(*, y, X, seg_ids=None, max_lag=None):
    y_arr = np.asarray(y, dtype=float)
    X_arr = np.asarray(X, dtype=float)
    stop_unless(
        check=X_arr.ndim == 2 and len(y_arr) == X_arr.shape[0],
        message="invalid OLS design matrix or target dimensions",
    )
    n, p = X_arr.shape
    stop_unless(check=n > p, message=f"insufficient observations for OLS: n={n}, p={p}")

    rank = int(np.linalg.matrix_rank(X_arr))
    if rank < p:
        return {
            "rank_deficient": True,
            "n_obs": n,
            "n_params": p,
            "rank": rank,
        }

    beta, _, _, _ = np.linalg.lstsq(X_arr, y_arr, rcond=None)
    resid = y_arr - X_arr @ beta
    rss = float(np.dot(resid, resid))
    y_mean = float(np.mean(y_arr))
    tss = float(np.dot(y_arr - y_mean, y_arr - y_mean))
    r2 = (1.0 - rss / tss) if tss > 0.0 else None
    adj_r2 = (
        1.0 - (rss / (n - p)) / (tss / (n - 1))
        if (tss > 0.0 and n > p)
        else None
    )
    resid_sd = float(np.std(resid, ddof=1))

    if max_lag is None:
        hac_lag = max(1, int(math.floor(4.0 * ((n / 100.0) ** (2.0 / 9.0)))))
    else:
        stop_unless(
            check=isinstance(max_lag, int) and not isinstance(max_lag, bool) and max_lag >= 0,
            message=f"max_lag must be a non-negative integer: {max_lag}",
        )
        hac_lag = max_lag

    if seg_ids is None:
        segs = np.zeros(n, dtype=int)
    else:
        segs = np.asarray(seg_ids)
        stop_unless(check=len(segs) == n, message="seg_ids length must match y")

    scores = X_arr * resid[:, None]
    meat = scores.T @ scores
    for lag in range(1, hac_lag + 1):
        weight = 1.0 - lag / (hac_lag + 1.0)
        gamma = np.zeros((p, p), dtype=float)
        for seg in np.unique(segs):
            idx = np.where(segs == seg)[0]
            if len(idx) <= lag:
                continue
            s_seg = scores[idx]
            gamma += s_seg[lag:].T @ s_seg[:-lag]
        meat += weight * (gamma + gamma.T)

    xtx_inv = np.linalg.inv(X_arr.T @ X_arr)
    cov = (n / (n - p)) * (xtx_inv @ meat @ xtx_inv)
    se = np.sqrt(np.maximum(np.diag(cov), 0.0))
    t_stats = np.where(se > 0.0, beta / se, np.nan)
    p_vals = [_normal_two_sided_p(z=float(t_val)) for t_val in t_stats]
    ac1 = within_segment_lag1_autocorr(values=resid, seg_ids=segs)

    return {
        "rank_deficient": False,
        "n_obs": n,
        "n_params": p,
        "rank": rank,
        "beta": beta,
        "se": se,
        "t_stats": t_stats,
        "p_values": p_vals,
        "cov": cov,
        "r2": r2,
        "adj_r2": adj_r2,
        "resid_sd": resid_sd,
        "resid": resid,
        "rho1": ac1["rho1"],
        "rho1_pairs": ac1["n_pairs"],
        "hac_lag": hac_lag,
    }


def _model_columns(*, regime_spec, model_name):
    base_cols = [item["name"] for item in regime_spec]
    if model_name == "base":
        return base_cols
    if model_name == "asym_l":
        return base_cols + ["l_pos", "l_neg"]
    raise CheckFailed(message=f"unknown model name: {model_name}")


def _build_design_matrix(*, rows, columns, target_key, include_intercept):
    n = len(rows)
    col_offset = 1 if include_intercept else 0
    X = np.empty((n, len(columns) + col_offset), dtype=float)
    if include_intercept:
        X[:, 0] = 1.0
    for j, col in enumerate(columns):
        X[:, j + col_offset] = [float(r[col]) for r in rows]
    y = np.asarray([float(r[target_key]) for r in rows], dtype=float)
    return y, X


def _extract_model_summary(*, ols_res, model_name, base_col_count, include_intercept):
    if ols_res["rank_deficient"]:
        return {
            "rank_deficient": True,
            "n_obs": ols_res["n_obs"],
            "n_params": ols_res["n_params"],
            "rank": ols_res["rank"],
        }

    offset = (1 if include_intercept else 0) + base_col_count
    out = {
        "rank_deficient": False,
        "n_obs": ols_res["n_obs"],
        "n_params": ols_res["n_params"],
        "hac_lag": ols_res["hac_lag"],
        "r2": ols_res["r2"],
        "adj_r2": ols_res["adj_r2"],
        "resid_sd": ols_res["resid_sd"],
        "rho1": ols_res["rho1"],
        "rho1_pairs": ols_res["rho1_pairs"],
        "beta": [float(v) for v in ols_res["beta"]],
        "se": [float(v) for v in ols_res["se"]],
        "t_stats": [None if math.isnan(float(v)) else float(v) for v in ols_res["t_stats"]],
        "p_values": ols_res["p_values"],
    }

    if model_name == "asym_l":
        bp = float(ols_res["beta"][offset])
        bn = float(ols_res["beta"][offset + 1])
        cov = ols_res["cov"]
        var_diff = float(cov[offset, offset] + cov[offset + 1, offset + 1] - 2.0 * cov[offset, offset + 1])
        z_diff = (bp - bn) / math.sqrt(var_diff) if var_diff > 0.0 else None
        p_diff = _normal_two_sided_p(z=z_diff)
        sub_b = ols_res["beta"][offset : offset + 2]
        sub_cov = cov[offset : offset + 2, offset : offset + 2]
        wald_joint = (
            float(sub_b @ np.linalg.inv(sub_cov) @ sub_b)
            if int(np.linalg.matrix_rank(sub_cov)) == 2
            else None
        )
        p_joint = _chi2_df2_p(stat=wald_joint)
        out["added_terms"] = {
            "l_pos": {
                "coef": bp,
                "se": float(ols_res["se"][offset]),
                "t": float(ols_res["t_stats"][offset]),
                "p_value": ols_res["p_values"][offset],
            },
            "l_neg": {
                "coef": bn,
                "se": float(ols_res["se"][offset + 1]),
                "t": float(ols_res["t_stats"][offset + 1]),
                "p_value": ols_res["p_values"][offset + 1],
            },
            "wald_equality_z": z_diff,
            "wald_equality_p": p_diff,
            "wald_joint_chi2": wald_joint,
            "wald_joint_p": p_joint,
        }
    return out


def _summarize_spread(*, rows):
    values = np.asarray([r["l_t"] for r in rows], dtype=float)
    n_obs = int(len(values))
    if n_obs == 0:
        return {
            "n_obs": 0,
            "mean": None,
            "std": None,
            "min": None,
            "max": None,
            "count_pos": 0,
            "count_neg": 0,
            "count_zero": 0,
            "share_pos": None,
        }
    count_pos = int(np.sum(values > 0.0))
    return {
        "n_obs": n_obs,
        "mean": float(np.mean(values)),
        "std": float(np.std(values, ddof=1)) if n_obs > 1 else None,
        "min": float(np.min(values)),
        "max": float(np.max(values)),
        "count_pos": count_pos,
        "count_neg": int(np.sum(values < 0.0)),
        "count_zero": int(np.sum(values == 0.0)),
        "share_pos": float(count_pos / n_obs),
    }


def validate_spread_config_and_data(
    *,
    config_path,
    base_directory=None,
    output_directory_override=None,
):
    resolved_config_path = Path(config_path).resolve()
    stop_unless(
        check=resolved_config_path.exists(),
        message=f"missing config file: {resolved_config_path}",
    )
    with resolved_config_path.open("r", encoding="utf-8") as handle:
        loaded_config = yaml.safe_load(handle)
    stop_unless(check=isinstance(loaded_config, dict), message="config must be a YAML mapping")

    required_sections = ("paths", "estimation", "regimes", "subperiods", "plateau_detection", "plot", "output")
    for sec in required_sections:
        stop_unless(check=sec in loaded_config, message=f"missing config section: {sec}")

    code_root = (
        Path(base_directory).resolve()
        if base_directory is not None
        else resolved_config_path.parent.parent
    )

    paths_cfg = loaded_config["paths"]
    for key in ("pillar_workbook", "aligned_cny_cnh_csv", "bloomberg_workbook", "bloomberg_sheet_name", "output_directory"):
        stop_unless(
            check=isinstance(paths_cfg.get(key), str) and len(paths_cfg[key].strip()) > 0,
            message=f"invalid paths.{key}",
        )
    pillar_path = _resolve_path(base_directory=code_root, raw_path=paths_cfg["pillar_workbook"])
    aligned_path = _resolve_path(base_directory=code_root, raw_path=paths_cfg["aligned_cny_cnh_csv"])
    bbg_path = _resolve_path(base_directory=code_root, raw_path=paths_cfg["bloomberg_workbook"])
    output_dir = (
        Path(output_directory_override).resolve()
        if output_directory_override is not None
        else _resolve_path(base_directory=code_root, raw_path=paths_cfg["output_directory"])
    )
    for label, p in (
        ("pillar_workbook", pillar_path),
        ("aligned_cny_cnh_csv", aligned_path),
        ("bloomberg_workbook", bbg_path),
    ):
        stop_unless(check=p.exists(), message=f"missing {label}: {p}")

    est_cfg = loaded_config["estimation"]
    include_intercept = est_cfg.get("include_intercept")
    close_tol = est_cfg.get("close_identity_tolerance")
    excl_seg = est_cfg.get("sensitivity_exclude_segment")
    max_gap_days = est_cfg.get("max_predictor_gap_days")

    stop_unless(check=isinstance(include_intercept, bool), message="include_intercept must be boolean")
    stop_unless(
        check=isinstance(close_tol, (int, float)) and not isinstance(close_tol, bool) and close_tol > 0.0,
        message=f"close_identity_tolerance must be > 0: {close_tol}",
    )
    stop_unless(
        check=isinstance(max_gap_days, int) and not isinstance(max_gap_days, bool) and max_gap_days >= 1,
        message=f"max_predictor_gap_days must be >= 1: {max_gap_days}",
    )

    regimes_cfg = loaded_config["regimes"]
    stop_unless(
        check=isinstance(regimes_cfg, dict) and set(regimes_cfg.keys()) == {"regime_2", "regime_3"},
        message="regimes must define exactly regime_2 and regime_3",
    )
    validated_regimes = {}
    max_param_count = 0
    for rname, reg_list in regimes_cfg.items():
        stop_unless(check=isinstance(reg_list, list) and len(reg_list) >= 1, message=f"empty regime {rname}")
        seen_names = set()
        parsed = []
        for item in reg_list:
            name = item.get("name")
            col = item.get("source_column")
            stop_unless(
                check=isinstance(name, str) and len(name) > 0 and name not in seen_names,
                message=f"invalid or duplicate regressor name in {rname}: {name}",
            )
            stop_unless(check=col in RAW_COLUMNS, message=f"invalid source_column in {rname}: {col}")
            seen_names.add(name)
            parsed.append({"name": name, "source_column": col})
        validated_regimes[rname] = tuple(parsed)
        max_param_count = max(max_param_count, len(parsed) + 2 + (1 if include_intercept else 0))

    subperiods_cfg = loaded_config["subperiods"]
    stop_unless(check=isinstance(subperiods_cfg, list) and len(subperiods_cfg) >= 1, message="empty subperiods")
    validated_subperiods = []
    prev_end = None
    for idx, seg in enumerate(subperiods_cfg, start=1):
        start_d = _parse_iso_date(value=seg.get("start_date"), field_name=f"subperiods[{idx}].start_date")
        end_d = _parse_iso_date(value=seg.get("end_date"), field_name=f"subperiods[{idx}].end_date")
        rname = seg.get("regime")
        stop_unless(check=start_d <= end_d, message=f"subperiod {idx} start_date > end_date")
        stop_unless(check=rname in validated_regimes, message=f"subperiod {idx} unknown regime: {rname}")
        if prev_end is not None:
            stop_unless(check=prev_end < start_d, message=f"subperiod {idx} overlaps or is unsorted")
        prev_end = end_d
        validated_subperiods.append(
            {
                "segment": idx,
                "start_date": start_d,
                "end_date": end_d,
                "regime": rname,
            }
        )

    stop_unless(
        check=isinstance(excl_seg, int) and not isinstance(excl_seg, bool) and 1 <= excl_seg <= len(validated_subperiods),
        message=f"invalid sensitivity_exclude_segment: {excl_seg}",
    )

    pl_cfg = loaded_config["plateau_detection"]
    pl_start = _parse_iso_date(value=pl_cfg.get("start_date"), field_name="plateau_detection.start_date")
    pl_win = pl_cfg.get("window_days")
    pl_max_range = pl_cfg.get("max_range_rmb")
    pl_min_run = pl_cfg.get("min_run_days")
    pl_merge_gap = pl_cfg.get("merge_gap_days")
    stop_unless(
        check=isinstance(pl_win, int) and not isinstance(pl_win, bool) and pl_win >= 2,
        message=f"invalid plateau window_days: {pl_win}",
    )
    stop_unless(
        check=isinstance(pl_max_range, (int, float)) and not isinstance(pl_max_range, bool) and pl_max_range > 0.0,
        message=f"invalid plateau max_range_rmb: {pl_max_range}",
    )
    stop_unless(
        check=isinstance(pl_min_run, int) and not isinstance(pl_min_run, bool) and pl_min_run >= 2,
        message=f"invalid plateau min_run_days: {pl_min_run}",
    )
    stop_unless(
        check=isinstance(pl_merge_gap, int) and not isinstance(pl_merge_gap, bool) and pl_merge_gap >= 0,
        message=f"invalid plateau merge_gap_days: {pl_merge_gap}",
    )

    input_sha256 = {
        "pillar_workbook": _file_sha256(path=pillar_path),
        "aligned_cny_cnh_csv": _file_sha256(path=aligned_path),
        "bloomberg_workbook": _file_sha256(path=bbg_path),
    }

    pillar_rows = _read_pillar_workbook(path=pillar_path)
    stop_unless(check=len(pillar_rows) >= max_param_count + 2, message="insufficient pillar rows")
    seen_dates = set()
    prev_d = None
    for row in pillar_rows:
        d = row["Date"]
        stop_unless(check=d not in seen_dates, message=f"duplicate pillar date: {d}")
        if prev_d is not None:
            stop_unless(check=prev_d < d, message=f"pillar dates not strictly increasing at {d}")
        seen_dates.add(d)
        prev_d = d
        for col in POSITIVE_RATE_COLUMNS:
            val = row[col]
            if val is not None:
                stop_unless(check=val > 0.0, message=f"non-positive pillar {col} on {d}: {val}")

    aligned_by_date = _read_aligned_cny_cnh_csv(path=aligned_path)
    bbg_data = load_bloomberg_consensus_workbook(
        path=bbg_path,
        sheet_name=paths_cfg["bloomberg_sheet_name"],
    )

    n_raw = len(pillar_rows)
    close_diffs = []
    predictor_rows = []
    all_reg_cols = {}
    for reg_list in validated_regimes.values():
        for item in reg_list:
            all_reg_cols[item["name"]] = item["source_column"]

    for i in range(n_raw):
        row = pillar_rows[i]
        d = row["Date"]
        al = aligned_by_date.get(d)
        if row["close"] is not None:
            stop_unless(
                check=al is not None and al["usdcny_t173"] is not None,
                message=f"aligned CNY-CNH CSV missing usdcny_t173 for pillar date {d}",
            )
            diff = abs(row["close"] - al["usdcny_t173"])
            stop_unless(
                check=diff <= float(close_tol),
                message=f"close vs usdcny_t173 mismatch on {d}: diff={diff}",
            )
            close_diffs.append(diff)

        y_val = None
        next_date = None
        if i < n_raw - 1 and row["S_CP"] is not None and pillar_rows[i + 1]["S_CP"] is not None:
            y_val = math.log(pillar_rows[i + 1]["S_CP"] / row["S_CP"])
            next_date = pillar_rows[i + 1]["Date"]

        rec = dict(row)
        rec["next_Date"] = next_date
        rec["y"] = y_val
        for reg_name, src_col in all_reg_cols.items():
            if i < n_raw - 1 and row["S_CP"] is not None and row[src_col] is not None:
                rec[reg_name] = math.log(row[src_col] / row["S_CP"])
            else:
                rec[reg_name] = None

        l_t = al["log_cnh_over_cny"] if (al is not None and al["log_cnh_over_cny"] is not None) else None
        rec["usdcnh_t173"] = al["usdcnh_t173"] if al is not None else None
        rec["l_t"] = l_t
        rec["l_pos"] = max(l_t, 0.0) if l_t is not None else None
        rec["l_neg"] = min(l_t, 0.0) if l_t is not None else None
        predictor_rows.append(rec)

    required_complete = (
        list(RAW_COLUMNS)
        + ["next_Date", "y"]
        + list(all_reg_cols.keys())
        + ["l_t", "l_pos", "l_neg"]
    )
    complete_rows = [r for r in predictor_rows if all(r.get(k) is not None for k in required_complete)]
    dropped_dates = [r["Date"].isoformat() for r in predictor_rows if any(r.get(k) is None for k in required_complete)]
    stop_unless(
        check=len(complete_rows) > max_param_count,
        message=f"insufficient complete rows: {len(complete_rows)}",
    )

    last_sub_end = validated_subperiods[-1]["end_date"]
    nine_seg_rows = [
        r
        for seg in validated_subperiods
        for r in complete_rows
        if seg["start_date"] <= r["Date"] <= seg["end_date"]
    ]
    post_rows_audit = [r for r in complete_rows if r["Date"] > last_sub_end]

    data_audit = {
        "n_raw_pillar_rows": n_raw,
        "raw_span": [pillar_rows[0]["Date"].isoformat(), pillar_rows[-1]["Date"].isoformat()],
        "close_rows_checked": len(close_diffs),
        "max_abs_close_vs_usdcny_diff": max(close_diffs) if close_diffs else 0.0,
        "n_complete_rows": len(complete_rows),
        "dropped_incomplete_dates": dropped_dates,
        "nine_segment_spread": _summarize_spread(rows=nine_seg_rows),
        "post_sample_spread": _summarize_spread(rows=post_rows_audit),
    }

    validated_config = {
        "config_path": resolved_config_path,
        "pillar_workbook": pillar_path,
        "aligned_cny_cnh_csv": aligned_path,
        "bloomberg_workbook": bbg_path,
        "bloomberg_sheet_name": paths_cfg["bloomberg_sheet_name"],
        "output_directory": output_dir,
        "include_intercept": include_intercept,
        "close_identity_tolerance": float(close_tol),
        "sensitivity_exclude_segment": excl_seg,
        "max_predictor_gap_days": max_gap_days,
        "regimes": validated_regimes,
        "subperiods": tuple(validated_subperiods),
        "plateau_detection": {
            "start_date": pl_start,
            "window_days": pl_win,
            "max_range_rmb": float(pl_max_range),
            "min_run_days": pl_min_run,
            "merge_gap_days": pl_merge_gap,
            "highlight_segments": pl_cfg.get("highlight_segments", []),
        },
        "plot": loaded_config["plot"],
        "output": loaded_config["output"],
        "loaded_config": loaded_config,
    }
    return {
        "config": validated_config,
        "complete_rows": complete_rows,
        "aligned_by_date": aligned_by_date,
        "bloomberg_data": bbg_data,
        "input_sha256": input_sha256,
        "data_audit": data_audit,
    }


def estimate_static_spread_ols(*, complete_rows, regimes, subperiods, include_intercept):
    seg_rows = {}
    all_9seg = []
    for seg in subperiods:
        rows_s = [r for r in complete_rows if seg["start_date"] <= r["Date"] <= seg["end_date"]]
        stop_unless(check=len(rows_s) > 0, message=f"empty subperiod {seg['segment']}")
        seg_rows[seg["segment"]] = (seg, rows_s)
        for r in rows_s:
            rr = dict(r)
            rr["seg_id"] = seg["segment"]
            rr["regime"] = seg["regime"]
            all_9seg.append(rr)

    post_rows = [r for r in complete_rows if r["Date"] > subperiods[-1]["end_date"]]

    by_regime = {}
    for rname in ("regime_2", "regime_3"):
        r_rows = [r for r in all_9seg if r["regime"] == rname]
        segs = [r["seg_id"] for r in r_rows]
        reg_spec = regimes[rname]
        by_regime[rname] = {"spread_summary": _summarize_spread(rows=r_rows)}
        for mname in MODEL_NAMES:
            cols = _model_columns(regime_spec=reg_spec, model_name=mname)
            y, X = _build_design_matrix(
                rows=r_rows,
                columns=cols,
                target_key="y",
                include_intercept=include_intercept,
            )
            res = ols_within_segment_hac(y=y, X=X, seg_ids=segs)
            by_regime[rname][mname] = _extract_model_summary(
                ols_res=res,
                model_name=mname,
                base_col_count=len(reg_spec),
                include_intercept=include_intercept,
            )

    by_subperiod = []
    static_resid_rows = []
    for seg_id, (seg, rows_s) in seg_rows.items():
        rname = seg["regime"]
        reg_spec = regimes[rname]
        entry = {
            "segment": seg_id,
            "regime": rname,
            "start_date": seg["start_date"].isoformat(),
            "end_date": seg["end_date"].isoformat(),
            "n_obs": len(rows_s),
            "spread_summary": _summarize_spread(rows=rows_s),
            "models": {},
        }
        for mname in MODEL_NAMES:
            cols = _model_columns(regime_spec=reg_spec, model_name=mname)
            y, X = _build_design_matrix(
                rows=rows_s,
                columns=cols,
                target_key="y",
                include_intercept=include_intercept,
            )
            res = ols_within_segment_hac(y=y, X=X)
            entry["models"][mname] = _extract_model_summary(
                ols_res=res,
                model_name=mname,
                base_col_count=len(reg_spec),
                include_intercept=include_intercept,
            )
            if mname == "base":
                stop_unless(
                    check=not res["rank_deficient"],
                    message=f"rank-deficient baseline static OLS in subperiod {seg_id}",
                )
                beta_vec = np.asarray(res["beta"], dtype=float)
                resids = y - X @ beta_vec
                for row_obj, e_val in zip(rows_s, resids):
                    static_resid_rows.append(
                        {
                            "Date": row_obj["Date"],
                            "next_Date": row_obj["next_Date"],
                            "seg_id": seg_id,
                            "regime": rname,
                            "y": float(row_obj["y"]),
                            "resid_stat": float(e_val),
                            "l_pos": float(row_obj["l_pos"]),
                            "l_neg": float(row_obj["l_neg"]),
                        }
                    )
        by_subperiod.append(entry)

    # Pooled regime_2 mechanical counterfactual formula (no intercept, c = 0)
    reg2_rows = [r for r in all_9seg if r["regime"] == "regime_2"]
    stop_unless(
        check=len(reg2_rows) > len(regimes["regime_2"]),
        message="insufficient regime_2 rows for mechanical formula",
    )
    reg2_cols = _model_columns(regime_spec=regimes["regime_2"], model_name="base")
    y_reg2, X_reg2 = _build_design_matrix(
        rows=reg2_rows,
        columns=reg2_cols,
        target_key="y",
        include_intercept=False,
    )
    mech_ols = ols_within_segment_hac(
        y=y_reg2,
        X=X_reg2,
        seg_ids=[r["seg_id"] for r in reg2_rows],
    )
    stop_unless(check=not mech_ols["rank_deficient"], message="rank-deficient mechanical regime_2 OLS")
    mech_gamma = np.asarray(mech_ols["beta"], dtype=float)
    mechanical_regime2_formula = {
        "columns": reg2_cols,
        "include_intercept": False,
        **_extract_model_summary(
            ols_res=mech_ols,
            model_name="base",
            base_col_count=len(reg2_cols),
            include_intercept=False,
        ),
    }

    def _compute_mech_residuals(*, rows_in):
        out = []
        if not rows_in:
            return out
        y_m, X_m = _build_design_matrix(
            rows=rows_in,
            columns=reg2_cols,
            target_key="y",
            include_intercept=False,
        )
        resids_m = y_m - X_m @ mech_gamma
        for row_obj, e_val in zip(rows_in, resids_m):
            out.append(
                {
                    "Date": row_obj["Date"],
                    "next_Date": row_obj["next_Date"],
                    "seg_id": row_obj.get("seg_id"),
                    "regime": row_obj.get("regime"),
                    "y": float(row_obj["y"]),
                    "resid_mech": float(e_val),
                    "l_pos": float(row_obj["l_pos"]),
                    "l_neg": float(row_obj["l_neg"]),
                }
            )
        return out

    mech_nine_seg_rows = _compute_mech_residuals(rows_in=all_9seg)
    mech_post_rows = _compute_mech_residuals(rows_in=post_rows)

    post_sample = {}
    if len(post_rows) > 0:
        for rname in ("regime_2", "regime_3"):
            reg_spec = regimes[rname]
            post_sample[rname] = {
                "first_date": post_rows[0]["Date"].isoformat(),
                "last_date": post_rows[-1]["Date"].isoformat(),
                "n_obs": len(post_rows),
                "spread_summary": _summarize_spread(rows=post_rows),
                "models": {},
            }
            for mname in MODEL_NAMES:
                cols = _model_columns(regime_spec=reg_spec, model_name=mname)
                y, X = _build_design_matrix(
                    rows=post_rows,
                    columns=cols,
                    target_key="y",
                    include_intercept=include_intercept,
                )
                res = ols_within_segment_hac(y=y, X=X)
                post_sample[rname]["models"][mname] = _extract_model_summary(
                    ols_res=res,
                    model_name=mname,
                    base_col_count=len(reg_spec),
                    include_intercept=include_intercept,
                )

    static_results = {
        "by_regime": by_regime,
        "by_subperiod": by_subperiod,
        "post_sample": post_sample,
        "mechanical_regime2_formula": mechanical_regime2_formula,
    }
    residual_bundle = {
        "static_nine_seg": static_resid_rows,
        "mech_nine_seg": mech_nine_seg_rows,
        "mech_post": mech_post_rows,
    }
    return static_results, residual_bundle


def estimate_direct_wedge_regressions(
    *,
    residual_bundle,
    aligned_by_date,
    bloomberg_data,
    last_subperiod_end,
    sensitivity_exclude_segment,
    max_predictor_gap_days,
):
    bbg_s_by_date = {
        d: math.log(bloomberg_data["cpr_by_date"][d] / bloomberg_data["forecast_by_date"][d])
        for d in bloomberg_data["forecast_by_date"]
    }

    static_rows = [
        {**r, "bbg_s": bbg_s_by_date.get(r["next_Date"])}
        for r in residual_bundle["static_nine_seg"]
    ]
    mech_rows = [
        {**r, "bbg_s": bbg_s_by_date.get(r["next_Date"])}
        for r in residual_bundle["mech_nine_seg"]
    ]
    mech_post_rows = [
        {**r, "bbg_s": bbg_s_by_date.get(r["next_Date"])}
        for r in residual_bundle["mech_post"]
    ]

    def _summarize_residual_series(*, rows_in, target_key, use_segs):
        n_obs = len(rows_in)
        if n_obs == 0:
            return {
                "n_obs": 0,
                "mean": None,
                "std": None,
                "rmse": None,
                "mae": None,
                "rho1": None,
                "rho1_pairs": 0,
                "corr_bbg_all": None,
                "n_bbg_all": 0,
                "corr_bbg_excl_seg": None,
                "n_bbg_excl_seg": 0,
            }
        vals = np.asarray([r[target_key] for r in rows_in], dtype=float)
        segs = np.asarray([r["seg_id"] for r in rows_in], dtype=int) if use_segs else np.zeros(n_obs, dtype=int)
        ac1 = within_segment_lag1_autocorr(values=vals, seg_ids=segs)

        bbg_all_x = [r["bbg_s"] for r in rows_in if r["bbg_s"] is not None]
        bbg_all_y = [r[target_key] for r in rows_in if r["bbg_s"] is not None]
        corr_all = (
            float(np.corrcoef(bbg_all_x, bbg_all_y)[0, 1])
            if len(bbg_all_x) >= 3 and np.std(bbg_all_x) > 0.0 and np.std(bbg_all_y) > 0.0
            else None
        )

        bbg_ex_x = [
            r["bbg_s"]
            for r in rows_in
            if r["bbg_s"] is not None and r.get("seg_id") != sensitivity_exclude_segment
        ]
        bbg_ex_y = [
            r[target_key]
            for r in rows_in
            if r["bbg_s"] is not None and r.get("seg_id") != sensitivity_exclude_segment
        ]
        corr_ex = (
            float(np.corrcoef(bbg_ex_x, bbg_ex_y)[0, 1])
            if len(bbg_ex_x) >= 3 and np.std(bbg_ex_x) > 0.0 and np.std(bbg_ex_y) > 0.0
            else None
        )

        return {
            "n_obs": n_obs,
            "mean": float(np.mean(vals)),
            "std": float(np.std(vals, ddof=1)) if n_obs > 1 else None,
            "rmse": float(math.sqrt(float(np.mean(vals ** 2)))),
            "mae": float(np.mean(np.abs(vals))),
            "rho1": ac1["rho1"],
            "rho1_pairs": ac1["n_pairs"],
            "corr_bbg_all": corr_all,
            "n_bbg_all": len(bbg_all_x),
            "corr_bbg_excl_seg": corr_ex,
            "n_bbg_excl_seg": len(bbg_ex_x),
        }

    def _fit_asym(*, rows_in, target_key, use_segs):
        segs = [r["seg_id"] for r in rows_in] if use_segs else None
        y, X = _build_design_matrix(
            rows=rows_in,
            columns=["l_pos", "l_neg"],
            target_key=target_key,
            include_intercept=True,
        )
        res = ols_within_segment_hac(y=y, X=X, seg_ids=segs)
        return _extract_model_summary(
            ols_res=res,
            model_name="asym_l",
            base_col_count=0,
            include_intercept=True,
        )

    bbg_overlap = [r for r in static_rows if r["bbg_s"] is not None]
    bbg_overlap_excl = [r for r in bbg_overlap if r["seg_id"] != sensitivity_exclude_segment]

    aligned_dates_sorted = sorted(
        d for d, v in aligned_by_date.items() if v["log_cnh_over_cny"] is not None
    )
    post_bbg_dates = sorted(d for d in bbg_s_by_date if d > last_subperiod_end)
    post_bbg_rows = []
    for d_real in post_bbg_dates:
        lo = 0
        hi = len(aligned_dates_sorted) - 1
        pos = -1
        while lo <= hi:
            mid = (lo + hi) // 2
            if aligned_dates_sorted[mid] < d_real:
                pos = mid
                lo = mid + 1
            else:
                hi = mid - 1
        stop_unless(
            check=pos >= 0,
            message=f"no aligned predictor date precedes post-sample realization {d_real}",
        )
        d_pred = aligned_dates_sorted[pos]
        gap = (d_real - d_pred).days
        stop_unless(
            check=gap <= max_predictor_gap_days,
            message=f"predictor gap {gap} days exceeds max_predictor_gap_days={max_predictor_gap_days} on {d_real}",
        )
        l_t = aligned_by_date[d_pred]["log_cnh_over_cny"]
        post_bbg_rows.append(
            {
                "Date": d_pred,
                "next_Date": d_real,
                "bbg_s": bbg_s_by_date[d_real],
                "l_pos": max(l_t, 0.0),
                "l_neg": min(l_t, 0.0),
            }
        )

    static_r2 = [r for r in static_rows if r["regime"] == "regime_2"]
    static_r3 = [r for r in static_rows if r["regime"] == "regime_3"]
    mech_r2 = [r for r in mech_rows if r["regime"] == "regime_2"]
    mech_r3 = [r for r in mech_rows if r["regime"] == "regime_3"]

    residual_diagnostics = {
        "within_subperiod_static_residual": {
            "all_segments": _summarize_residual_series(rows_in=static_rows, target_key="resid_stat", use_segs=True),
            "regime_2": _summarize_residual_series(rows_in=static_r2, target_key="resid_stat", use_segs=True),
            "regime_3": _summarize_residual_series(rows_in=static_r3, target_key="resid_stat", use_segs=True),
        },
        "mechanical_regime2_residual": {
            "all_segments": _summarize_residual_series(rows_in=mech_rows, target_key="resid_mech", use_segs=True),
            "regime_2": _summarize_residual_series(rows_in=mech_r2, target_key="resid_mech", use_segs=True),
            "regime_3": _summarize_residual_series(rows_in=mech_r3, target_key="resid_mech", use_segs=True),
            "post_sample": _summarize_residual_series(rows_in=mech_post_rows, target_key="resid_mech", use_segs=False),
        },
    }

    mech_post_block = None
    if len(mech_post_rows) > 0:
        mech_post_block = {
            "first_date": mech_post_rows[0]["Date"].isoformat(),
            "last_date": mech_post_rows[-1]["Date"].isoformat(),
            "asym_l": _fit_asym(rows_in=mech_post_rows, target_key="resid_mech", use_segs=False),
        }

    return {
        "residual_diagnostics": residual_diagnostics,
        "within_subperiod_static_residual": {
            "all_segments": {"asym_l": _fit_asym(rows_in=static_rows, target_key="resid_stat", use_segs=True)},
            "regime_2": {"asym_l": _fit_asym(rows_in=static_r2, target_key="resid_stat", use_segs=True)},
            "regime_3": {"asym_l": _fit_asym(rows_in=static_r3, target_key="resid_stat", use_segs=True)},
        },
        "mechanical_regime2_residual": {
            "all_segments": {"asym_l": _fit_asym(rows_in=mech_rows, target_key="resid_mech", use_segs=True)},
            "regime_2": {"asym_l": _fit_asym(rows_in=mech_r2, target_key="resid_mech", use_segs=True)},
            "regime_3": {"asym_l": _fit_asym(rows_in=mech_r3, target_key="resid_mech", use_segs=True)},
            "post_sample": mech_post_block,
        },
        "bloomberg_surprise": {
            "overlap_all": {"asym_l": _fit_asym(rows_in=bbg_overlap, target_key="bbg_s", use_segs=True)},
            "overlap_excl_segment": {"asym_l": _fit_asym(rows_in=bbg_overlap_excl, target_key="bbg_s", use_segs=True)},
            "post_sample": {
                "first_realization_date": post_bbg_rows[0]["next_Date"].isoformat() if post_bbg_rows else None,
                "last_realization_date": post_bbg_rows[-1]["next_Date"].isoformat() if post_bbg_rows else None,
                "asym_l": _fit_asym(rows_in=post_bbg_rows, target_key="bbg_s", use_segs=False),
            },
        },
    }


def detect_cpr_plateaus(*, bloomberg_data, plateau_config):
    cpr_by_date = bloomberg_data["cpr_by_date"]
    fc_by_date = bloomberg_data["forecast_by_date"]
    start_d = plateau_config["start_date"]
    window = plateau_config["window_days"]
    max_range = plateau_config["max_range_rmb"]
    min_run = plateau_config["min_run_days"]
    merge_gap = plateau_config["merge_gap_days"]

    dates = sorted(d for d in cpr_by_date if d >= start_d)
    stop_unless(check=len(dates) >= window, message="insufficient dates for plateau detection")
    cpr = np.asarray([cpr_by_date[d] for d in dates], dtype=float)
    wedge_pips = np.asarray(
        [(cpr_by_date[d] - fc_by_date[d]) * 1e4 if d in fc_by_date else np.nan for d in dates],
        dtype=float,
    )

    n = len(cpr)
    half = window // 2
    min_slice = min(10, window)
    is_flat = np.zeros(n, dtype=bool)
    for i in range(n):
        lo = max(0, i - half)
        hi = min(n, i + half + 1)
        if hi - lo >= min_slice:
            seg = cpr[lo:hi]
            if float(np.max(seg) - np.min(seg)) <= max_range:
                is_flat[i] = True

    raw_runs = []
    i = 0
    while i < n:
        if is_flat[i]:
            j = i
            while j < n and is_flat[j]:
                j += 1
            raw_runs.append([i, j - 1])
            i = j
        else:
            i += 1

    merged = []
    for run in raw_runs:
        if merged and (run[0] - merged[-1][1] - 1) <= merge_gap:
            merged[-1][1] = run[1]
        else:
            merged.append(run)

    retained = [tuple(r) for r in merged if (r[1] - r[0] + 1) >= min_run]

    plateaus = []
    in_plateau = np.zeros(n, dtype=bool)
    for idx, (i0, i1) in enumerate(retained, start=1):
        in_plateau[i0 : i1 + 1] = True
        seg = cpr[i0 : i1 + 1]
        dseg = np.diff(seg) * 1e4
        wseg = wedge_pips[i0 : i1 + 1]
        w_valid = wseg[~np.isnan(wseg)]
        plateaus.append(
            {
                "id": f"P{idx}",
                "start_date": dates[i0].isoformat(),
                "end_date": dates[i1].isoformat(),
                "fixing_days": int(i1 - i0 + 1),
                "min_cpr": float(np.min(seg)),
                "max_cpr": float(np.max(seg)),
                "range_pips": float((np.max(seg) - np.min(seg)) * 1e4),
                "sd_daily_change_pips": float(np.std(dseg, ddof=1)) if len(dseg) > 1 else None,
                "mean_wedge_pips": float(np.mean(w_valid)) if len(w_valid) > 0 else None,
            }
        )

    all_diffs = np.abs(np.diff(cpr)) * 1e4
    in_diffs = [
        abs(cpr[k] - cpr[k - 1]) * 1e4
        for k in range(1, n)
        if in_plateau[k] and in_plateau[k - 1]
    ]
    out_diffs = [
        abs(cpr[k] - cpr[k - 1]) * 1e4
        for k in range(1, n)
        if not (in_plateau[k] and in_plateau[k - 1])
    ]

    return {
        "sample_span": [dates[0].isoformat(), dates[-1].isoformat()],
        "n_fixing_days": n,
        "overall_mean_abs_daily_change_pips": float(np.mean(all_diffs)),
        "overall_sd_daily_change_pips": float(np.std(np.diff(cpr) * 1e4, ddof=1)),
        "mean_abs_daily_change_inside_plateaus_pips": float(np.mean(in_diffs)) if in_diffs else None,
        "mean_abs_daily_change_outside_plateaus_pips": float(np.mean(out_diffs)) if out_diffs else None,
        "plateaus": plateaus,
    }


def save_spread_artifacts(
    *,
    validated_config,
    input_sha256,
    data_audit,
    static_results,
    wedge_results,
    plateau_results,
):
    output_dir = validated_config["output_directory"]
    output_dir.mkdir(parents=True, exist_ok=True)
    results_path = output_dir / validated_config["output"]["results_filename"]
    record_path = output_dir / validated_config["output"]["run_record_filename"]

    results_payload = {
        "data_audit": data_audit,
        "static_ols": static_results,
        "direct_wedge_regressions": wedge_results,
        "plateau_detection": plateau_results,
    }
    with results_path.open("w", encoding="utf-8") as handle:
        json.dump(results_payload, handle, indent=2)
        handle.write("\n")

    run_record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "config_path": str(validated_config["config_path"]),
        "config": validated_config["loaded_config"],
        "input_sha256": input_sha256,
        "artifacts": {
            "results_json": str(results_path),
            "pillar_workbook": str(validated_config["pillar_workbook"]),
            "aligned_cny_cnh_csv": str(validated_config["aligned_cny_cnh_csv"]),
            "bloomberg_workbook": str(validated_config["bloomberg_workbook"]),
        },
        "summary": {
            "n_complete_rows": data_audit["n_complete_rows"],
            "n_nine_segment_rows": data_audit["nine_segment_spread"]["n_obs"],
            "n_detected_plateaus": len(plateau_results["plateaus"]),
        },
    }
    with record_path.open("w", encoding="utf-8") as handle:
        json.dump(run_record, handle, indent=2)
        handle.write("\n")

    return {
        "results": results_payload,
        "run_record": run_record,
        "results_path": results_path,
        "record_path": record_path,
    }


def run_cnh_cny_spread_analysis(
    *,
    config_path,
    base_directory=None,
    output_directory_override=None,
):
    validated = validate_spread_config_and_data(
        config_path=config_path,
        base_directory=base_directory,
        output_directory_override=output_directory_override,
    )
    cfg = validated["config"]
    static_results, residual_bundle = estimate_static_spread_ols(
        complete_rows=validated["complete_rows"],
        regimes=cfg["regimes"],
        subperiods=cfg["subperiods"],
        include_intercept=cfg["include_intercept"],
    )
    wedge_results = estimate_direct_wedge_regressions(
        residual_bundle=residual_bundle,
        aligned_by_date=validated["aligned_by_date"],
        bloomberg_data=validated["bloomberg_data"],
        last_subperiod_end=cfg["subperiods"][-1]["end_date"],
        sensitivity_exclude_segment=cfg["sensitivity_exclude_segment"],
        max_predictor_gap_days=cfg["max_predictor_gap_days"],
    )
    plateau_results = detect_cpr_plateaus(
        bloomberg_data=validated["bloomberg_data"],
        plateau_config=cfg["plateau_detection"],
    )
    return save_spread_artifacts(
        validated_config=cfg,
        input_sha256=validated["input_sha256"],
        data_audit=validated["data_audit"],
        static_results=static_results,
        wedge_results=wedge_results,
        plateau_results=plateau_results,
    )
