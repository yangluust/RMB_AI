from datetime import date, datetime, timezone
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import openpyxl
import yaml

RAW_COLUMNS = (
    "Date",
    "Xt830",
    "Xt1730",
    "S_CP",
    "close",
    "day_change",
    "night_change",
    "StDT",
    "St+1NT",
    "Sbart+1",
)
POSITIVE_RATE_COLUMNS = (
    "S_CP",
    "close",
    "StDT",
    "St+1NT",
    "Sbart+1",
)
CPR_DEVIATION_COLUMNS = (
    "Date",
    "close",
    "CPR_estimate",
    "CPR_deviation",
)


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
    if value is None:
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


def _read_raw_workbook(*, path):
    workbook = openpyxl.load_workbook(filename=path, read_only=True, data_only=True)
    try:
        sheet = workbook.active
        iterator = sheet.iter_rows(values_only=True)
        header = next(iterator, None)
        stop_unless(check=header is not None, message="input workbook is empty")
        header_names = [str(col) if col is not None else "" for col in header]
        missing = [col for col in RAW_COLUMNS if col not in header_names]
        stop_unless(check=not missing, message=f"missing required columns: {missing}")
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


def write_workbook(*, rows, columns, path):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Sheet1"
    sheet.append(list(columns))
    for row in rows:
        values = []
        for col in columns:
            value = row.get(col)
            if isinstance(value, date) and not isinstance(value, datetime):
                values.append(datetime(value.year, value.month, value.day))
            else:
                values.append(value)
        sheet.append(values)
    workbook.save(filename=target)


def validate_config_and_data(
    *,
    config_path,
    base_directory=None,
    cleaned_directory_override=None,
    output_directory_override=None,
):
    resolved_config_path = Path(config_path).resolve()
    stop_unless(check=resolved_config_path.exists(), message=f"missing config file: {resolved_config_path}")
    with resolved_config_path.open("r", encoding="utf-8") as handle:
        loaded_config = yaml.safe_load(handle)
    stop_unless(check=isinstance(loaded_config, dict), message="config must be a YAML mapping")

    for section in ("paths", "estimation", "regimes", "subperiods"):
        stop_unless(check=section in loaded_config, message=f"config missing required section: {section}")

    root_dir = (
        Path(base_directory).resolve()
        if base_directory is not None
        else resolved_config_path.parent.parent
    )

    paths_cfg = loaded_config["paths"]
    for key in ("input_workbook", "cleaned_directory", "output_directory"):
        stop_unless(
            check=isinstance(paths_cfg.get(key), str) and bool(paths_cfg[key].strip()),
            message=f"paths.{key} must be a non-empty string",
        )

    input_path = _resolve_path(base_directory=root_dir, raw_path=paths_cfg["input_workbook"])
    cleaned_dir = (
        Path(cleaned_directory_override).resolve()
        if cleaned_directory_override is not None
        else _resolve_path(base_directory=root_dir, raw_path=paths_cfg["cleaned_directory"])
    )
    output_dir = (
        Path(output_directory_override).resolve()
        if output_directory_override is not None
        else _resolve_path(base_directory=root_dir, raw_path=paths_cfg["output_directory"])
    )
    stop_unless(check=input_path.exists(), message=f"missing input workbook: {input_path}")

    est_cfg = loaded_config["estimation"]
    include_intercept = est_cfg.get("include_intercept")
    stop_unless(check=isinstance(include_intercept, bool), message="estimation.include_intercept must be boolean")

    window_size = est_cfg.get("window_size")
    stop_unless(
        check=isinstance(window_size, int) and not isinstance(window_size, bool),
        message="estimation.window_size must be an integer",
    )

    identity_tolerance = est_cfg.get("identity_tolerance")
    stop_unless(
        check=isinstance(identity_tolerance, (int, float))
        and not isinstance(identity_tolerance, bool)
        and float(identity_tolerance) > 0.0,
        message="estimation.identity_tolerance must be positive",
    )

    regimes_cfg = loaded_config["regimes"]
    stop_unless(check=isinstance(regimes_cfg, dict) and len(regimes_cfg) > 0, message="regimes must be non-empty")
    validated_regimes = {}
    max_param_count = 0
    for regime_name, specs in regimes_cfg.items():
        stop_unless(
            check=isinstance(specs, list) and len(specs) > 0,
            message=f"regime {regime_name} must define a non-empty regressor list",
        )
        seen_names = set()
        parsed_specs = []
        for entry in specs:
            stop_unless(check=isinstance(entry, dict), message=f"invalid regressor entry in {regime_name}")
            reg_name = entry.get("name")
            src_col = entry.get("source_column")
            stop_unless(
                check=isinstance(reg_name, str) and bool(reg_name.strip()),
                message=f"regressor name missing in {regime_name}",
            )
            stop_unless(check=reg_name not in seen_names, message=f"duplicate regressor {reg_name} in {regime_name}")
            stop_unless(
                check=src_col in POSITIVE_RATE_COLUMNS and src_col != "S_CP",
                message=f"invalid source_column {src_col} in {regime_name}",
            )
            seen_names.add(reg_name)
            parsed_specs.append({"name": reg_name, "source_column": src_col})
        validated_regimes[regime_name] = tuple(parsed_specs)
        param_count = len(parsed_specs) + (1 if include_intercept else 0)
        max_param_count = max(max_param_count, param_count)

    stop_unless(
        check=window_size >= max_param_count + 2,
        message=f"window_size ({window_size}) must be at least {max_param_count + 2}",
    )

    subperiods_cfg = loaded_config["subperiods"]
    stop_unless(
        check=isinstance(subperiods_cfg, list) and len(subperiods_cfg) > 0,
        message="subperiods must be non-empty",
    )
    validated_subperiods = []
    previous_end = None
    for idx, entry in enumerate(subperiods_cfg, start=1):
        stop_unless(check=isinstance(entry, dict), message=f"subperiod {idx} must be a mapping")
        start_d = _parse_iso_date(value=entry.get("start_date"), field_name=f"subperiods[{idx}].start_date")
        end_d = _parse_iso_date(value=entry.get("end_date"), field_name=f"subperiods[{idx}].end_date")
        regime = entry.get("regime")
        stop_unless(check=start_d <= end_d, message=f"subperiod {idx} has start_date > end_date")
        stop_unless(check=regime in validated_regimes, message=f"subperiod {idx} references unknown regime: {regime}")
        if previous_end is not None:
            stop_unless(
                check=previous_end < start_d,
                message=f"subperiod {idx} overlaps or is unsorted ({previous_end} >= {start_d})",
            )
        previous_end = end_d
        validated_subperiods.append(
            {
                "start_date": start_d,
                "end_date": end_d,
                "regime": regime,
            }
        )

    input_sha256 = _file_sha256(path=input_path)
    raw_rows = _read_raw_workbook(path=input_path)
    stop_unless(check=len(raw_rows) >= window_size + 2, message="raw workbook has too few rows")

    seen_dates = set()
    previous_date = None
    for row in raw_rows:
        current_date = row["Date"]
        stop_unless(check=current_date not in seen_dates, message=f"duplicate date in raw workbook: {current_date}")
        if previous_date is not None:
            stop_unless(
                check=previous_date < current_date,
                message=f"raw workbook dates are not strictly increasing at {current_date}",
            )
        seen_dates.add(current_date)
        previous_date = current_date
        for col in POSITIVE_RATE_COLUMNS:
            val = row[col]
            if val is not None:
                stop_unless(
                    check=val > 0.0,
                    message=f"non-positive rate in column {col} on {current_date}: {val}",
                )

    validated = {
        "config_path": resolved_config_path,
        "input_workbook": input_path,
        "cleaned_directory": cleaned_dir,
        "output_directory": output_dir,
        "window_size": window_size,
        "include_intercept": include_intercept,
        "identity_tolerance": float(identity_tolerance),
        "regimes": validated_regimes,
        "subperiods": tuple(validated_subperiods),
        "loaded_config": loaded_config,
    }
    return validated, raw_rows, input_sha256


def run_regime_rolling_regression(*, raw_rows, regime_spec, window_size, include_intercept):
    total_rows = len(raw_rows)
    regressor_names = [item["name"] for item in regime_spec]
    num_regressors = len(regime_spec)
    num_params = num_regressors + (1 if include_intercept else 0)

    complete_rows = []
    for n in range(total_rows):
        base = dict(raw_rows[n])
        cp_curr = base["S_CP"]
        cp_next = raw_rows[n + 1]["S_CP"] if n < total_rows - 1 else None

        if n < total_rows - 1 and cp_curr is not None and cp_next is not None and cp_curr > 0.0 and cp_next > 0.0:
            base["CPt+1/CP"] = math.log(cp_next / cp_curr)
        else:
            base["CPt+1/CP"] = None

        for item in regime_spec:
            col_name = item["name"]
            src_val = base[item["source_column"]]
            if n < total_rows - 1 and cp_curr is not None and src_val is not None and cp_curr > 0.0 and src_val > 0.0:
                base[col_name] = math.log(src_val / cp_curr)
            else:
                base[col_name] = None

        required_fields = list(RAW_COLUMNS) + ["CPt+1/CP"] + regressor_names
        if all(base[field] is not None for field in required_fields):
            complete_rows.append(base)

    num_complete = len(complete_rows)
    stop_unless(
        check=num_complete >= window_size + 1,
        message=f"insufficient complete rows ({num_complete}) for window_size={window_size}",
    )

    y_all = np.array([row["CPt+1/CP"] for row in complete_rows], dtype=float)
    x_core = np.array(
        [[row[name] for name in regressor_names] for row in complete_rows],
        dtype=float,
    )
    if include_intercept:
        design_all = np.column_stack([np.ones(num_complete, dtype=float), x_core])
    else:
        design_all = x_core

    rolling_params = {}
    rolling_adj_r2 = {}
    for end_idx in range(window_size, num_complete + 1):
        start_idx = end_idx - window_size
        z_window = design_all[start_idx:end_idx]
        y_window = y_all[start_idx:end_idx]
        beta, _, rank, _ = np.linalg.lstsq(z_window, y_window, rcond=None)
        stop_unless(
            check=rank == num_params,
            message=f"rank-deficient design matrix ending at row {end_idx - 1} ({complete_rows[end_idx - 1]['Date']})",
        )
        residuals = y_window - z_window @ beta
        sse = float(np.dot(residuals, residuals))
        y_centered = y_window - float(np.mean(y_window))
        sst = float(np.dot(y_centered, y_centered))
        if sst > 0.0:
            r2 = 1.0 - sse / sst
            adj_r2 = 1.0 - (1.0 - r2) * (window_size - 1) / (window_size - num_params)
        else:
            adj_r2 = None
        aligned_idx = end_idx - 1
        rolling_params[aligned_idx] = beta
        rolling_adj_r2[aligned_idx] = adj_r2

    output_rows = []
    for t in range(window_size - 1, num_complete):
        record = dict(complete_rows[t])
        beta_t = rolling_params[t]
        offset = 0
        if include_intercept:
            record["Coef_Constant"] = float(beta_t[0])
            offset = 1
        for j in range(num_regressors):
            record[f"Coef_X{j + 1}"] = float(beta_t[offset + j])
        record["Adj_R2"] = rolling_adj_r2[t]

        if t == window_size - 1:
            record["y_estimate"] = None
            record["deviation"] = None
        else:
            beta_prev = rolling_params[t - 1]
            y_hat = float(np.dot(design_all[t], beta_prev))
            record["y_estimate"] = y_hat
            record["deviation"] = float(y_all[t] - y_hat)
        output_rows.append(record)

    return output_rows


def estimate_regime_rolling_deviations(*, raw_rows, regimes, window_size, include_intercept):
    regime_tables = {}
    for regime_name, regime_spec in regimes.items():
        regime_tables[regime_name] = run_regime_rolling_regression(
            raw_rows=raw_rows,
            regime_spec=regime_spec,
            window_size=window_size,
            include_intercept=include_intercept,
        )
    return regime_tables


def stitch_subperiod_deviations(*, regime_tables, subperiods, window_size):
    stitched = []
    for idx, segment_spec in enumerate(subperiods, start=1):
        regime_name = segment_spec["regime"]
        start_d = segment_spec["start_date"]
        end_d = segment_spec["end_date"]
        source_rows = regime_tables[regime_name]
        segment = [
            dict(row)
            for row in source_rows
            if start_d <= row["Date"] <= end_d
        ]
        stop_unless(
            check=len(segment) > 0,
            message=f"subperiod {idx} ({start_d} to {end_d}, {regime_name}) matched zero rows",
        )
        if len(segment) > window_size:
            for j in range(window_size):
                segment[j]["deviation"] = None
        for row in segment:
            row.setdefault("DT/CP", None)
            row.setdefault("Coef_X3", None)
        stitched.extend(segment)

    seen_dates = set()
    previous_date = None
    for row in stitched:
        current_date = row["Date"]
        stop_unless(check=current_date not in seen_dates, message=f"duplicate stitched date: {current_date}")
        if previous_date is not None:
            stop_unless(
                check=previous_date < current_date,
                message=f"stitched dates are not strictly increasing at {current_date}",
            )
        seen_dates.add(current_date)
        previous_date = current_date

    return stitched


def construct_cpr_deviation(*, combined_rows, identity_tolerance):
    cpr_rows = []
    for k, row in enumerate(combined_rows):
        if k == 0 or combined_rows[k - 1]["deviation"] is None:
            cpr_estimate = None
            cpr_deviation = None
        else:
            prev_deviation = float(combined_rows[k - 1]["deviation"])
            s_cp = float(row["S_CP"])
            cpr_estimate = math.exp(math.log(s_cp) - prev_deviation)
            cpr_deviation = math.log(s_cp) - math.log(cpr_estimate)
            stop_unless(
                check=abs(cpr_deviation - prev_deviation) <= identity_tolerance,
                message=f"CPR deviation identity exceeded tolerance on {row['Date']}",
            )
        cpr_rows.append(
            {
                "Date": row["Date"],
                "close": row["close"],
                "CPR_estimate": cpr_estimate,
                "CPR_deviation": cpr_deviation,
            }
        )
    return cpr_rows


def _pearson_pair_stats(*, x_values, y_values):
    n_pairs = len(x_values)
    if n_pairs < 2:
        return {
            "n_pairs": n_pairs,
            "autocorrelation": None,
            "se": None,
            "z_stat": None,
            "p_value": None,
        }
    x_arr = np.asarray(x_values, dtype=float)
    y_arr = np.asarray(y_values, dtype=float)
    x_centered = x_arr - float(np.mean(x_arr))
    y_centered = y_arr - float(np.mean(y_arr))
    denom = math.sqrt(float(np.dot(x_centered, x_centered)) * float(np.dot(y_centered, y_centered)))
    if denom == 0.0:
        return {
            "n_pairs": n_pairs,
            "autocorrelation": None,
            "se": 1.0 / math.sqrt(n_pairs),
            "z_stat": None,
            "p_value": None,
        }
    rho = float(np.dot(x_centered, y_centered) / denom)
    se = 1.0 / math.sqrt(n_pairs)
    z_stat = rho / se
    p_value = math.erfc(abs(z_stat) / math.sqrt(2.0))
    return {
        "n_pairs": n_pairs,
        "autocorrelation": rho,
        "se": se,
        "z_stat": z_stat,
        "p_value": p_value,
    }


def compute_within_regime_autocorrelations(
    *,
    cpr_rows,
    combined_rows,
    subperiods,
    regimes,
    window_size,
    include_intercept,
    lags,
):
    stop_unless(check=len(cpr_rows) > 0, message="cpr_rows must be non-empty")
    stop_unless(
        check=len(combined_rows) == len(cpr_rows),
        message=f"combined_rows length ({len(combined_rows)}) must match cpr_rows length ({len(cpr_rows)})",
    )
    stop_unless(check=len(subperiods) > 0, message="subperiods must be non-empty")
    stop_unless(check=isinstance(regimes, dict) and len(regimes) > 0, message="regimes must be non-empty")
    stop_unless(
        check=isinstance(window_size, int) and not isinstance(window_size, bool) and window_size >= 3,
        message=f"window_size must be an integer >= 3: {window_size}",
    )
    stop_unless(check=isinstance(include_intercept, bool), message="include_intercept must be boolean")
    stop_unless(check=len(lags) > 0, message="lags must be non-empty")

    regime_param_counts = {}
    for regime_name, specs in regimes.items():
        p_count = len(specs) + (1 if include_intercept else 0)
        stop_unless(
            check=window_size > p_count,
            message=f"window_size ({window_size}) must exceed parameter count ({p_count}) for {regime_name}",
        )
        regime_param_counts[regime_name] = p_count

    validated_lags = []
    seen_lags = set()
    for lag in lags:
        stop_unless(
            check=isinstance(lag, int) and not isinstance(lag, bool) and lag >= 1,
            message=f"lag must be a positive integer: {lag}",
        )
        stop_unless(check=lag not in seen_lags, message=f"duplicate lag: {lag}")
        seen_lags.add(lag)
        validated_lags.append(lag)

    parsed_subperiods = []
    for idx, entry in enumerate(subperiods, start=1):
        start_d = _parse_iso_date(value=entry["start_date"], field_name=f"subperiods[{idx}].start_date")
        end_d = _parse_iso_date(value=entry["end_date"], field_name=f"subperiods[{idx}].end_date")
        regime = entry["regime"]
        stop_unless(check=start_d <= end_d, message=f"subperiod {idx} has start_date > end_date")
        stop_unless(check=regime in regime_param_counts, message=f"subperiod {idx} references unknown regime: {regime}")
        parsed_subperiods.append(
            {
                "segment": idx,
                "start_date": start_d,
                "end_date": end_d,
                "regime": regime,
            }
        )

    parsed_dates = [
        _parse_iso_date(value=row["Date"], field_name=f"cpr_rows[{k}].Date")
        for k, row in enumerate(cpr_rows)
    ]
    combined_dates = [
        _parse_iso_date(value=row["Date"], field_name=f"combined_rows[{k}].Date")
        for k, row in enumerate(combined_rows)
    ]
    stop_unless(check=parsed_dates == combined_dates, message="cpr_rows and combined_rows dates do not match")

    values = [
        _to_optional_float(value=row["CPR_deviation"], field_name=f"cpr_rows[{k}].CPR_deviation")
        for k, row in enumerate(cpr_rows)
    ]
    adj_r2_values = [
        _to_optional_float(value=row["Adj_R2"], field_name=f"combined_rows[{k}].Adj_R2")
        for k, row in enumerate(combined_rows)
    ]

    # Map each non-missing CPR_deviation[k] to the subperiod of its generating predictor row k - 1,
    # and collect the rolling training window Adj_R2 / R2 from row k - 2 (the window that produced y_hat[k - 1]).
    row_segment = [None] * len(cpr_rows)
    segment_obs = {seg["segment"]: [] for seg in parsed_subperiods}
    for k, val in enumerate(values):
        if val is None:
            continue
        stop_unless(
            check=k >= 2,
            message=f"non-missing CPR_deviation at row {k} lacks both predictor row k-1 and training window row k-2",
        )
        gen_date = parsed_dates[k - 1]
        matched = [
            seg
            for seg in parsed_subperiods
            if seg["start_date"] <= gen_date <= seg["end_date"]
        ]
        stop_unless(
            check=len(matched) == 1,
            message=f"generating date {gen_date} (for realization {parsed_dates[k]}) matched {len(matched)} subperiods",
        )
        seg = matched[0]
        seg_id = seg["segment"]
        train_date = parsed_dates[k - 2]
        stop_unless(
            check=seg["start_date"] <= train_date <= seg["end_date"],
            message=f"training window endpoint {train_date} falls outside subperiod {seg_id}",
        )
        adj_r2 = adj_r2_values[k - 2]
        stop_unless(
            check=adj_r2 is not None,
            message=f"missing Adj_R2 on training window row {k - 2} ({train_date})",
        )
        p_count = regime_param_counts[seg["regime"]]
        r2 = 1.0 - (1.0 - adj_r2) * (window_size - p_count) / (window_size - 1)
        row_segment[k] = seg_id
        segment_obs[seg_id].append((k, parsed_dates[k], val, adj_r2, r2))

    regime_order = []
    for seg in parsed_subperiods:
        if seg["regime"] not in regime_order:
            regime_order.append(seg["regime"])

    pooled_pairs_by_regime = {
        regime: {lag: ([], []) for lag in validated_lags}
        for regime in regime_order
    }
    pooled_pairs_all = {lag: ([], []) for lag in validated_lags}

    segment_results = []
    for seg in parsed_subperiods:
        seg_id = seg["segment"]
        regime = seg["regime"]
        obs = segment_obs[seg_id]
        obs_vals = [item[2] for item in obs]
        obs_adj_r2 = [item[3] for item in obs]
        obs_r2 = [item[4] for item in obs]
        lag_stats = {}
        for lag in validated_lags:
            x_vals = []
            y_vals = []
            for k, _, val, _, _ in obs:
                if k >= lag and row_segment[k - lag] == seg_id and values[k - lag] is not None:
                    x_vals.append(values[k - lag])
                    y_vals.append(val)
            lag_stats[str(lag)] = _pearson_pair_stats(x_values=x_vals, y_values=y_vals)
            pooled_pairs_by_regime[regime][lag][0].extend(x_vals)
            pooled_pairs_by_regime[regime][lag][1].extend(y_vals)
            pooled_pairs_all[lag][0].extend(x_vals)
            pooled_pairs_all[lag][1].extend(y_vals)

        segment_results.append(
            {
                "segment": seg_id,
                "regime": regime,
                "start_date": seg["start_date"].isoformat(),
                "end_date": seg["end_date"].isoformat(),
                "first_realization_date": obs[0][1].isoformat() if obs else None,
                "last_realization_date": obs[-1][1].isoformat() if obs else None,
                "n_obs": len(obs_vals),
                "mean": float(np.mean(obs_vals)) if obs_vals else None,
                "std": float(np.std(obs_vals, ddof=1)) if len(obs_vals) >= 2 else None,
                "mean_adj_r2": float(np.mean(obs_adj_r2)) if obs_adj_r2 else None,
                "mean_r2": float(np.mean(obs_r2)) if obs_r2 else None,
                "lags": lag_stats,
            }
        )

    by_regime = {}
    for regime in regime_order:
        regime_segments = [item for item in segment_results if item["regime"] == regime]
        regime_items = [
            item
            for seg in parsed_subperiods
            if seg["regime"] == regime
            for item in segment_obs[seg["segment"]]
        ]
        regime_vals = [item[2] for item in regime_items]
        regime_adj_r2 = [item[3] for item in regime_items]
        regime_r2 = [item[4] for item in regime_items]
        by_regime[regime] = {
            "segments": [item["segment"] for item in regime_segments],
            "n_obs": len(regime_vals),
            "mean": float(np.mean(regime_vals)) if regime_vals else None,
            "std": float(np.std(regime_vals, ddof=1)) if len(regime_vals) >= 2 else None,
            "mean_adj_r2": float(np.mean(regime_adj_r2)) if regime_adj_r2 else None,
            "mean_r2": float(np.mean(regime_r2)) if regime_r2 else None,
            "lags": {
                str(lag): _pearson_pair_stats(
                    x_values=pooled_pairs_by_regime[regime][lag][0],
                    y_values=pooled_pairs_by_regime[regime][lag][1],
                )
                for lag in validated_lags
            },
        }

    all_items = [item for obs in segment_obs.values() for item in obs]
    all_vals = [item[2] for item in all_items]
    all_adj_r2 = [item[3] for item in all_items]
    all_r2 = [item[4] for item in all_items]
    pooled_all = {
        "segments": [seg["segment"] for seg in parsed_subperiods],
        "n_obs": len(all_vals),
        "mean": float(np.mean(all_vals)) if all_vals else None,
        "std": float(np.std(all_vals, ddof=1)) if len(all_vals) >= 2 else None,
        "mean_adj_r2": float(np.mean(all_adj_r2)) if all_adj_r2 else None,
        "mean_r2": float(np.mean(all_r2)) if all_r2 else None,
        "lags": {
            str(lag): _pearson_pair_stats(
                x_values=pooled_pairs_all[lag][0],
                y_values=pooled_pairs_all[lag][1],
            )
            for lag in validated_lags
        },
    }

    return {
        "lags": validated_lags,
        "by_subperiod": segment_results,
        "by_regime": by_regime,
        "pooled_within_subperiod": pooled_all,
    }


def load_bloomberg_consensus_workbook(*, path, sheet_name="bloomberg consensus"):
    workbook_path = Path(path).resolve()
    stop_unless(
        check=workbook_path.exists(),
        message=f"missing Bloomberg consensus workbook: {workbook_path}",
    )
    workbook = openpyxl.load_workbook(filename=workbook_path, read_only=True, data_only=True)
    try:
        stop_unless(
            check=sheet_name in workbook.sheetnames,
            message=f"sheet '{sheet_name}' not found in {workbook_path}",
        )
        sheet = workbook[sheet_name]
        rows = list(sheet.iter_rows(values_only=True))
    finally:
        workbook.close()

    stop_unless(check=len(rows) >= 2, message=f"Bloomberg workbook is empty: {workbook_path}")
    header = [str(col).strip() if col is not None else "" for col in rows[0][:4]]
    stop_unless(
        check=header == ["Date", "Bloomberg consensus", "Date", "CPR"],
        message=f"unexpected Bloomberg header columns: {header}",
    )

    def _parse_series(*, date_col, value_col, series_name):
        series = {}
        previous_date = None
        skipped_anchors = []
        for excel_row, raw_row in enumerate(rows[1:], start=2):
            d_cell = raw_row[date_col] if len(raw_row) > date_col else None
            v_cell = raw_row[value_col] if len(raw_row) > value_col else None
            if d_cell is None and v_cell is None:
                continue
            val = _to_optional_float(value=v_cell, field_name=f"{series_name}[row {excel_row}]")
            stop_unless(
                check=val is not None and val > 0.0,
                message=f"non-positive or missing {series_name} rate at row {excel_row}: {v_cell}",
            )
            if excel_row == 2 and isinstance(d_cell, str) and d_cell.strip() == "#NAME?":
                skipped_anchors.append(
                    {
                        "series": series_name,
                        "excel_row": excel_row,
                        "raw_date_cell": d_cell,
                        "value": val,
                    }
                )
                continue
            parsed_d = _parse_iso_date(value=d_cell, field_name=f"{series_name}_Date[row {excel_row}]")
            stop_unless(
                check=parsed_d not in series,
                message=f"duplicate {series_name} date: {parsed_d}",
            )
            if previous_date is not None:
                stop_unless(
                    check=previous_date < parsed_d,
                    message=f"{series_name} dates are not strictly increasing at {parsed_d}",
                )
            previous_date = parsed_d
            series[parsed_d] = val
        stop_unless(check=len(series) > 0, message=f"no valid dated rows in {series_name}")
        return series, skipped_anchors

    forecast_by_date, skipped_fc = _parse_series(
        date_col=0,
        value_col=1,
        series_name="FCCNYFIX",
    )
    cpr_by_date, skipped_cpr = _parse_series(
        date_col=2,
        value_col=3,
        series_name="CNYMUSD",
    )

    missing_cpr = sorted(set(forecast_by_date) - set(cpr_by_date))
    stop_unless(
        check=not missing_cpr,
        message=f"FCCNYFIX contains dates absent from CNYMUSD: {missing_cpr[:5]}",
    )
    return {
        "forecast_by_date": forecast_by_date,
        "cpr_by_date": cpr_by_date,
        "skipped_anchor_rows": skipped_fc + skipped_cpr,
    }


def _summarize_surprise_pair(*, records, bbg_key, cpr_key):
    x = np.asarray([rec[bbg_key] for rec in records], dtype=float)
    y = np.asarray([rec[cpr_key] for rec in records], dtype=float)
    n_obs = len(x)
    if n_obs == 0:
        return {
            "n_obs": 0,
            "bbg_mean": None,
            "bbg_std": None,
            "cpr_mean": None,
            "cpr_std": None,
            "pearson_r": None,
            "pearson_p_value": None,
            "sign_agreement": None,
        }
    corr = _pearson_pair_stats(x_values=x, y_values=y)
    nonzero_mask = (x != 0.0) & (y != 0.0)
    sign_agree = (
        float(np.mean(np.sign(x[nonzero_mask]) == np.sign(y[nonzero_mask])))
        if np.any(nonzero_mask)
        else None
    )
    return {
        "n_obs": n_obs,
        "bbg_mean": float(np.mean(x)),
        "bbg_std": float(np.std(x, ddof=1)) if n_obs >= 2 else None,
        "cpr_mean": float(np.mean(y)),
        "cpr_std": float(np.std(y, ddof=1)) if n_obs >= 2 else None,
        "pearson_r": corr["autocorrelation"],
        "pearson_p_value": corr["p_value"],
        "sign_agreement": sign_agree,
    }


def _within_segment_autocorr_for_records(*, records, value_key, lags, regime_order):
    by_seg = {}
    for rec in records:
        by_seg.setdefault(rec["segment"], []).append(rec)

    pooled_all = {lag: ([], []) for lag in lags}
    pooled_regime = {reg: {lag: ([], []) for lag in lags} for reg in regime_order}
    by_subperiod = {}

    for seg_id in sorted(by_seg):
        seg_recs = by_seg[seg_id]
        regime = seg_recs[0]["regime"]
        by_k = {rec["k"]: rec[value_key] for rec in seg_recs}
        seg_lags = {}
        for lag in lags:
            xs = []
            ys = []
            for rec in seg_recs:
                k = rec["k"]
                if (k - lag) in by_k:
                    xs.append(by_k[k - lag])
                    ys.append(rec[value_key])
            seg_lags[str(lag)] = _pearson_pair_stats(x_values=xs, y_values=ys)
            pooled_all[lag][0].extend(xs)
            pooled_all[lag][1].extend(ys)
            pooled_regime[regime][lag][0].extend(xs)
            pooled_regime[regime][lag][1].extend(ys)
        by_subperiod[str(seg_id)] = seg_lags

    return {
        "by_subperiod": by_subperiod,
        "by_regime": {
            reg: {
                str(lag): _pearson_pair_stats(
                    x_values=pooled_regime[reg][lag][0],
                    y_values=pooled_regime[reg][lag][1],
                )
                for lag in lags
            }
            for reg in regime_order
        },
        "pooled_within_subperiod": {
            str(lag): _pearson_pair_stats(
                x_values=pooled_all[lag][0],
                y_values=pooled_all[lag][1],
            )
            for lag in lags
        },
    }


def compute_bloomberg_surprise_comparison(
    *,
    cpr_rows,
    combined_rows,
    subperiods,
    bloomberg_data,
    lags,
    cpr_identity_tolerance=1e-9,
    sensitivity_exclude_segment=None,
):
    stop_unless(check=len(cpr_rows) > 0, message="cpr_rows must be non-empty")
    stop_unless(
        check=len(combined_rows) == len(cpr_rows),
        message=f"combined_rows length ({len(combined_rows)}) must match cpr_rows length ({len(cpr_rows)})",
    )
    stop_unless(check=len(subperiods) > 0, message="subperiods must be non-empty")
    stop_unless(check=len(lags) > 0, message="lags must be non-empty")
    stop_unless(
        check=isinstance(cpr_identity_tolerance, (int, float))
        and not isinstance(cpr_identity_tolerance, bool)
        and float(cpr_identity_tolerance) > 0.0,
        message=f"cpr_identity_tolerance must be positive: {cpr_identity_tolerance}",
    )

    validated_lags = []
    seen_lags = set()
    for lag in lags:
        stop_unless(
            check=isinstance(lag, int) and not isinstance(lag, bool) and lag >= 1,
            message=f"lag must be a positive integer: {lag}",
        )
        stop_unless(check=lag not in seen_lags, message=f"duplicate lag: {lag}")
        seen_lags.add(lag)
        validated_lags.append(lag)

    parsed_subperiods = []
    regime_order = []
    for idx, entry in enumerate(subperiods, start=1):
        start_d = _parse_iso_date(value=entry["start_date"], field_name=f"subperiods[{idx}].start_date")
        end_d = _parse_iso_date(value=entry["end_date"], field_name=f"subperiods[{idx}].end_date")
        regime = entry["regime"]
        stop_unless(check=start_d <= end_d, message=f"subperiod {idx} has start_date > end_date")
        if regime not in regime_order:
            regime_order.append(regime)
        parsed_subperiods.append(
            {
                "segment": idx,
                "start_date": start_d,
                "end_date": end_d,
                "regime": regime,
            }
        )

    cpr_dates = [
        _parse_iso_date(value=row["Date"], field_name=f"cpr_rows[{k}].Date")
        for k, row in enumerate(cpr_rows)
    ]
    combined_dates = [
        _parse_iso_date(value=row["Date"], field_name=f"combined_rows[{k}].Date")
        for k, row in enumerate(combined_rows)
    ]
    stop_unless(check=cpr_dates == combined_dates, message="cpr_rows and combined_rows dates do not match")

    forecast_by_date = bloomberg_data["forecast_by_date"]
    cpr_bbg_by_date = bloomberg_data["cpr_by_date"]

    max_scp_diff = 0.0
    for k, row in enumerate(combined_rows):
        d = combined_dates[k]
        s_cp = _to_optional_float(value=row["S_CP"], field_name=f"combined_rows[{k}].S_CP")
        stop_unless(check=s_cp is not None and s_cp > 0.0, message=f"invalid S_CP on {d}")
        stop_unless(check=d in cpr_bbg_by_date, message=f"CNYMUSD missing date {d} from combined_rows")
        diff = abs(cpr_bbg_by_date[d] - s_cp)
        stop_unless(
            check=diff <= float(cpr_identity_tolerance),
            message=f"CNYMUSD ({cpr_bbg_by_date[d]}) != S_CP ({s_cp}) on {d} (diff={diff})",
        )
        max_scp_diff = max(max_scp_diff, diff)

    overlap_records = []
    for k, row in enumerate(cpr_rows):
        d = cpr_dates[k]
        dev_val = _to_optional_float(value=row["CPR_deviation"], field_name=f"cpr_rows[{k}].CPR_deviation")
        if dev_val is None or d not in forecast_by_date:
            continue
        stop_unless(check=k >= 1, message=f"non-missing CPR_deviation at row {k} lacks prior generating row")
        gen_date = cpr_dates[k - 1]
        matched = [
            seg
            for seg in parsed_subperiods
            if seg["start_date"] <= gen_date <= seg["end_date"]
        ]
        stop_unless(
            check=len(matched) == 1,
            message=f"generating date {gen_date} (for realization {d}) matched {len(matched)} subperiods",
        )
        seg = matched[0]
        s_cp = float(combined_rows[k]["S_CP"])
        cpr_est = _to_optional_float(value=row["CPR_estimate"], field_name=f"cpr_rows[{k}].CPR_estimate")
        stop_unless(check=cpr_est is not None and cpr_est > 0.0, message=f"invalid CPR_estimate on {d}")
        fc = float(forecast_by_date[d])
        cpr_bbg = float(cpr_bbg_by_date[d])
        overlap_records.append(
            {
                "k": k,
                "Date": d,
                "segment": seg["segment"],
                "regime": seg["regime"],
                "S_CP": s_cp,
                "FCCNYFIX": fc,
                "CPR_estimate": cpr_est,
                "cpr_dev_log": dev_val,
                "cpr_dev_lvl": s_cp - cpr_est,
                "bbg_surp_log": math.log(cpr_bbg) - math.log(fc),
                "bbg_surp_lvl": cpr_bbg - fc,
            }
        )

    stop_unless(check=len(overlap_records) >= 2, message="fewer than 2 overlapping CPR/Bloomberg observations")

    def _summarize_group(*, recs):
        return {
            "first_date": recs[0]["Date"].isoformat(),
            "last_date": recs[-1]["Date"].isoformat(),
            "log": _summarize_surprise_pair(records=recs, bbg_key="bbg_surp_log", cpr_key="cpr_dev_log"),
            "level": _summarize_surprise_pair(records=recs, bbg_key="bbg_surp_lvl", cpr_key="cpr_dev_lvl"),
        }

    overall = _summarize_group(recs=overlap_records)
    by_regime = {}
    for reg in regime_order:
        reg_recs = [rec for rec in overlap_records if rec["regime"] == reg]
        if reg_recs:
            by_regime[reg] = {
                "segments": sorted({rec["segment"] for rec in reg_recs}),
                **_summarize_group(recs=reg_recs),
            }

    by_subperiod = []
    for seg in parsed_subperiods:
        seg_recs = [rec for rec in overlap_records if rec["segment"] == seg["segment"]]
        if seg_recs:
            by_subperiod.append(
                {
                    "segment": seg["segment"],
                    "regime": seg["regime"],
                    "start_date": seg["start_date"].isoformat(),
                    "end_date": seg["end_date"].isoformat(),
                    **_summarize_group(recs=seg_recs),
                }
            )

    sensitivity = None
    if sensitivity_exclude_segment is not None:
        stop_unless(
            check=isinstance(sensitivity_exclude_segment, int)
            and not isinstance(sensitivity_exclude_segment, bool),
            message=f"sensitivity_exclude_segment must be an integer: {sensitivity_exclude_segment}",
        )
        excl_all = [rec for rec in overlap_records if rec["segment"] != sensitivity_exclude_segment]
        excluded_segs = [seg for seg in parsed_subperiods if seg["segment"] == sensitivity_exclude_segment]
        stop_unless(
            check=len(excluded_segs) == 1,
            message=f"sensitivity_exclude_segment {sensitivity_exclude_segment} not found in subperiods",
        )
        excl_regime = excluded_segs[0]["regime"]
        excl_reg_recs = [
            rec
            for rec in overlap_records
            if rec["regime"] == excl_regime and rec["segment"] != sensitivity_exclude_segment
        ]
        sensitivity = {
            "excluded_segment": sensitivity_exclude_segment,
            "excluded_regime": excl_regime,
            "overall_excluding_segment": _summarize_group(recs=excl_all) if excl_all else None,
            "regime_excluding_segment": _summarize_group(recs=excl_reg_recs) if excl_reg_recs else None,
        }

    autocorr_cpr = _within_segment_autocorr_for_records(
        records=overlap_records,
        value_key="cpr_dev_log",
        lags=validated_lags,
        regime_order=regime_order,
    )
    autocorr_bbg = _within_segment_autocorr_for_records(
        records=overlap_records,
        value_key="bbg_surp_log",
        lags=validated_lags,
        regime_order=regime_order,
    )

    last_cpr_date = cpr_dates[-1]
    post_sample_lvl = [
        cpr_bbg_by_date[d] - forecast_by_date[d]
        for d in sorted(forecast_by_date)
        if d > last_cpr_date
    ]
    post_sample_summary = None
    if post_sample_lvl:
        post_arr = np.asarray(post_sample_lvl, dtype=float)
        post_dates = [d for d in sorted(forecast_by_date) if d > last_cpr_date]
        post_sample_summary = {
            "first_date": post_dates[0].isoformat(),
            "last_date": post_dates[-1].isoformat(),
            "n_obs": len(post_sample_lvl),
            "level_mean": float(np.mean(post_arr)),
            "level_std": float(np.std(post_arr, ddof=1)) if len(post_sample_lvl) >= 2 else None,
            "level_min": float(np.min(post_arr)),
            "level_max": float(np.max(post_arr)),
        }

    return {
        "data_audit": {
            "skipped_anchor_rows": bloomberg_data["skipped_anchor_rows"],
            "bbg_forecast_count": len(forecast_by_date),
            "bbg_forecast_span": [min(forecast_by_date).isoformat(), max(forecast_by_date).isoformat()],
            "bbg_cpr_count": len(cpr_bbg_by_date),
            "bbg_cpr_span": [min(cpr_bbg_by_date).isoformat(), max(cpr_bbg_by_date).isoformat()],
            "max_abs_diff_cnymusd_vs_s_cp": max_scp_diff,
            "overlap_count": len(overlap_records),
            "overlap_span": [overlap_records[0]["Date"].isoformat(), overlap_records[-1]["Date"].isoformat()],
            "post_sample_bloomberg_surprise": post_sample_summary,
        },
        "lags": validated_lags,
        "overall": overall,
        "by_regime": by_regime,
        "by_subperiod": by_subperiod,
        "sensitivity": sensitivity,
        "autocorrelation": {
            "cpr_deviation_log": autocorr_cpr,
            "bloomberg_surprise_log": autocorr_bbg,
        },
    }


def _regime_columns(*, regime_spec, include_intercept):
    regressor_names = [item["name"] for item in regime_spec]
    coef_names = (["Coef_Constant"] if include_intercept else []) + [
        f"Coef_X{j + 1}" for j in range(len(regime_spec))
    ]
    return (
        list(RAW_COLUMNS)
        + ["CPt+1/CP"]
        + regressor_names
        + coef_names
        + ["Adj_R2", "y_estimate", "deviation"]
    )


def _stitched_columns(*, regimes, include_intercept):
    first_regime = next(iter(regimes.values()))
    base_cols = _regime_columns(regime_spec=first_regime, include_intercept=include_intercept)
    seen = set(base_cols)
    for regime_spec in regimes.values():
        for col in _regime_columns(regime_spec=regime_spec, include_intercept=include_intercept):
            if col not in seen:
                base_cols.append(col)
                seen.add(col)
    return base_cols


def save_artifacts(*, regime_tables, combined_rows, cpr_rows, validated_config, input_sha256):
    cleaned_dir = validated_config["cleaned_directory"]
    output_dir = validated_config["output_directory"]
    include_intercept = validated_config["include_intercept"]
    regimes = validated_config["regimes"]

    cleaned_paths = {}
    for regime_name, rows in regime_tables.items():
        cols = _regime_columns(regime_spec=regimes[regime_name], include_intercept=include_intercept)
        path = cleaned_dir / f"{regime_name}_rolling_deviation.xlsx"
        write_workbook(rows=rows, columns=cols, path=path)
        cleaned_paths[regime_name] = str(path)

    stitched_cols = _stitched_columns(regimes=regimes, include_intercept=include_intercept)
    combined_path = cleaned_dir / "combined_df.xlsx"
    write_workbook(rows=combined_rows, columns=stitched_cols, path=combined_path)

    cpr_path = output_dir / "cpr_deviation.xlsx"
    write_workbook(rows=cpr_rows, columns=CPR_DEVIATION_COLUMNS, path=cpr_path)

    non_missing_deviation = sum(1 for row in combined_rows if row["deviation"] is not None)
    non_missing_cpr = sum(1 for row in cpr_rows if row["CPR_deviation"] is not None)

    run_record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "input_workbook": str(validated_config["input_workbook"]),
        "input_sha256": input_sha256,
        "config_path": str(validated_config["config_path"]),
        "config": validated_config["loaded_config"],
        "artifacts": {
            "cleaned_regimes": cleaned_paths,
            "combined_df": str(combined_path),
            "cpr_deviation": str(cpr_path),
        },
        "summary": {
            "regime_row_counts": {name: len(rows) for name, rows in regime_tables.items()},
            "combined_rows": len(combined_rows),
            "combined_non_missing_deviation": non_missing_deviation,
            "cpr_rows": len(cpr_rows),
            "cpr_non_missing_deviation": non_missing_cpr,
            "first_date": combined_rows[0]["Date"].isoformat(),
            "last_date": combined_rows[-1]["Date"].isoformat(),
        },
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    record_path = output_dir / "run_record.json"
    with record_path.open("w", encoding="utf-8") as handle:
        json.dump(run_record, handle, indent=2)
        handle.write("\n")

    return {
        "regime_tables": regime_tables,
        "combined_rows": combined_rows,
        "cpr_rows": cpr_rows,
        "run_record": run_record,
    }


def replicate_cpr_deviation(
    *,
    config_path,
    base_directory=None,
    cleaned_directory_override=None,
    output_directory_override=None,
):
    validated_config, raw_rows, input_sha256 = validate_config_and_data(
        config_path=config_path,
        base_directory=base_directory,
        cleaned_directory_override=cleaned_directory_override,
        output_directory_override=output_directory_override,
    )
    regime_tables = estimate_regime_rolling_deviations(
        raw_rows=raw_rows,
        regimes=validated_config["regimes"],
        window_size=validated_config["window_size"],
        include_intercept=validated_config["include_intercept"],
    )
    combined_rows = stitch_subperiod_deviations(
        regime_tables=regime_tables,
        subperiods=validated_config["subperiods"],
        window_size=validated_config["window_size"],
    )
    cpr_rows = construct_cpr_deviation(
        combined_rows=combined_rows,
        identity_tolerance=validated_config["identity_tolerance"],
    )
    return save_artifacts(
        regime_tables=regime_tables,
        combined_rows=combined_rows,
        cpr_rows=cpr_rows,
        validated_config=validated_config,
        input_sha256=input_sha256,
    )
