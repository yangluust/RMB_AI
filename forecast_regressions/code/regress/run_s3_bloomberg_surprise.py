#!/usr/bin/env python3
"""S3 raw-revision regression replacing daily fixing deviations with Bloomberg Consensus CPR Surprise.

Specification source of truth: forecast_regressions/doc/s3_bloomberg_surprise.md.
Baseline S3 artifacts are read-only and never overwritten.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import math
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from patsy import dmatrix
from scipy import stats

SCRIPT_DIR = Path(__file__).resolve().parent
CODE_DIR = SCRIPT_DIR.parent
ROOT_DIR = CODE_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from bridge import absorb, ols_cluster  # noqa: E402
from paths import RAW  # noqa: E402

DEFAULT_CONFIG_PATH = RAW / "config" / "s3_bloomberg_surprise.json"
PANEL_KEY = ["date", "company", "target_id"]
XML_NS = {
    "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}
EXPECTED_BLOOMBERG_HEADER = ["Date", "Bloomberg consensus", "Date", "CPR"]


class CheckFailed(Exception):
    def __init__(self, *, message: str) -> None:
        self.message = message
        super().__init__(message)


def stop_unless(*, check: bool, message: str) -> None:
    if not bool(check):
        raise CheckFailed(message=message)


def _file_sha256(*, path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _resolve_path(*, base_directory: Path, raw_path: str) -> Path:
    candidate = Path(raw_path)
    if candidate.is_absolute():
        return candidate
    return (base_directory / candidate).resolve()


def _parse_iso_date(*, value: str, field_name: str) -> datetime.date:
    stop_unless(
        check=isinstance(value, str) and bool(value.strip()),
        message=f"{field_name} must be a non-empty ISO date string",
    )
    try:
        return datetime.date.fromisoformat(value.strip())
    except ValueError as exc:
        raise CheckFailed(message=f"{field_name} is not a valid ISO date: {value}") from exc


def _parse_xlsx_date_cell(
    *,
    cell_type: str | None,
    raw_value: str | None,
    date_origin: datetime.date,
    field_name: str,
) -> datetime.date:
    stop_unless(check=raw_value is not None, message=f"{field_name} is missing")
    if cell_type in ("s", "inlineStr", "str"):
        return _parse_iso_date(value=raw_value, field_name=field_name)
    try:
        serial = float(raw_value)
    except (TypeError, ValueError) as exc:
        raise CheckFailed(message=f"{field_name} is not a valid Excel date cell: {raw_value}") from exc
    stop_unless(
        check=math.isfinite(serial) and abs(serial - round(serial)) < 1e-9,
        message=f"{field_name} is not an integer Excel serial date: {raw_value}",
    )
    return date_origin + datetime.timedelta(days=int(round(serial)))


def _parse_positive_float(*, raw_value: str | None, field_name: str) -> float:
    stop_unless(check=raw_value is not None, message=f"{field_name} is missing")
    try:
        numeric = float(raw_value)
    except (TypeError, ValueError) as exc:
        raise CheckFailed(message=f"{field_name} is not numeric: {raw_value}") from exc
    stop_unless(
        check=math.isfinite(numeric) and numeric > 0.0,
        message=f"{field_name} must be finite and strictly positive: {raw_value}",
    )
    return numeric


def load_bloomberg_consensus_xlsx(*, path: Path, sheet_name: str) -> dict:
    """Read rawdata/FCCNYFIX-CNYMUSD.xlsx without external Excel packages."""
    workbook_path = Path(path).resolve()
    stop_unless(check=workbook_path.exists(), message=f"missing Bloomberg workbook: {workbook_path}")

    with zipfile.ZipFile(workbook_path, mode="r") as archive:
        names = set(archive.namelist())
        stop_unless(check="xl/workbook.xml" in names, message=f"invalid xlsx workbook: {workbook_path}")
        stop_unless(check="xl/_rels/workbook.xml.rels" in names, message=f"missing workbook rels: {workbook_path}")

        wb_root = ET.fromstring(archive.read("xl/workbook.xml"))
        wb_pr = wb_root.find("m:workbookPr", XML_NS)
        date1904 = wb_pr is not None and wb_pr.attrib.get("date1904", "").lower() in ("1", "true")
        date_origin = datetime.date(1904, 1, 1) if date1904 else datetime.date(1899, 12, 30)

        rels_root = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        rel_map = {el.attrib["Id"]: el.attrib["Target"] for el in rels_root}

        sheet_target = None
        rel_attr = f"{{{XML_NS['r']}}}id"
        for sheet_el in wb_root.findall(".//m:sheet", XML_NS):
            if sheet_el.attrib.get("name") == sheet_name:
                rel_id = sheet_el.attrib[rel_attr]
                target = rel_map[rel_id].lstrip("/")
                sheet_target = target if target.startswith("xl/") else f"xl/{target}"
                break
        stop_unless(
            check=sheet_target is not None and sheet_target in names,
            message=f"sheet '{sheet_name}' not found in {workbook_path}",
        )

        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in names:
            ss_root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            for si in ss_root.findall("m:si", XML_NS):
                shared_strings.append("".join(t.text or "" for t in si.findall(".//m:t", XML_NS)))

        sheet_root = ET.fromstring(archive.read(sheet_target))
        parsed_rows: list[tuple[int, dict[str, tuple[str | None, str | None]]]] = []
        for row_el in sheet_root.findall(".//m:sheetData/m:row", XML_NS):
            excel_row = int(row_el.attrib["r"])
            cells: dict[str, tuple[str | None, str | None]] = {}
            for cell_el in row_el.findall("m:c", XML_NS):
                ref = cell_el.attrib["r"]
                col_letters = "".join(ch for ch in ref if ch.isalpha())
                cell_type = cell_el.attrib.get("t")
                if cell_type == "inlineStr":
                    raw_val = "".join(t.text or "" for t in cell_el.findall(".//m:is//m:t", XML_NS))
                else:
                    v_el = cell_el.find("m:v", XML_NS)
                    raw_val = v_el.text if v_el is not None else None
                    if cell_type == "s" and raw_val is not None:
                        raw_val = shared_strings[int(raw_val)]
                cells[col_letters] = (cell_type, raw_val)
            parsed_rows.append((excel_row, cells))

    stop_unless(check=len(parsed_rows) >= 2, message=f"Bloomberg workbook has fewer than 2 rows: {workbook_path}")
    header_row_num, header_cells = parsed_rows[0]
    stop_unless(check=header_row_num == 1, message=f"expected header on Excel row 1, found row {header_row_num}")
    header = [
        (header_cells.get(col, (None, None))[1] or "").strip()
        for col in ("A", "B", "C", "D")
    ]
    stop_unless(
        check=header == EXPECTED_BLOOMBERG_HEADER,
        message=f"unexpected Bloomberg header columns: {header}",
    )

    def _extract_series(*, date_col: str, value_col: str, series_name: str) -> tuple[dict[datetime.date, float], list[dict]]:
        series: dict[datetime.date, float] = {}
        previous_date: datetime.date | None = None
        skipped_anchors: list[dict] = []
        for excel_row, cells in parsed_rows[1:]:
            d_type, d_raw = cells.get(date_col, (None, None))
            _v_type, v_raw = cells.get(value_col, (None, None))
            if d_raw is None and v_raw is None:
                continue
            rate = _parse_positive_float(raw_value=v_raw, field_name=f"{series_name}[row {excel_row}]")
            if excel_row == 2 and d_raw is not None and d_raw.strip() == "#NAME?":
                skipped_anchors.append(
                    {
                        "series": series_name,
                        "excel_row": excel_row,
                        "raw_date_cell": d_raw.strip(),
                        "value": rate,
                    }
                )
                continue
            parsed_date = _parse_xlsx_date_cell(
                cell_type=d_type,
                raw_value=d_raw,
                date_origin=date_origin,
                field_name=f"{series_name}_Date[row {excel_row}]",
            )
            stop_unless(
                check=parsed_date not in series,
                message=f"duplicate {series_name} date: {parsed_date}",
            )
            if previous_date is not None:
                stop_unless(
                    check=previous_date < parsed_date,
                    message=f"{series_name} dates are not strictly increasing at {parsed_date}",
                )
            previous_date = parsed_date
            series[parsed_date] = rate
        stop_unless(check=len(series) > 0, message=f"no valid dated rows in {series_name}")
        return series, skipped_anchors

    forecast_by_date, skipped_fc = _extract_series(date_col="A", value_col="B", series_name="FCCNYFIX")
    cpr_by_date, skipped_cpr = _extract_series(date_col="C", value_col="D", series_name="CNYMUSD")

    missing_cpr = sorted(set(forecast_by_date) - set(cpr_by_date))
    stop_unless(
        check=not missing_cpr,
        message=f"FCCNYFIX contains dates absent from CNYMUSD: {missing_cpr[:5]}",
    )

    daily_records = [
        {
            "fixing_date": pd.Timestamp(day),
            "fccnyfix": forecast_by_date[day],
            "cnymusd": cpr_by_date[day],
            "bbg_surprise_log": math.log(cpr_by_date[day]) - math.log(forecast_by_date[day]),
            "bbg_surprise_bp": 10000.0 * (math.log(cpr_by_date[day]) - math.log(forecast_by_date[day])),
        }
        for day in sorted(forecast_by_date)
    ]
    daily_df = pd.DataFrame(daily_records)
    return {
        "daily_df": daily_df,
        "forecast_by_date": forecast_by_date,
        "cpr_by_date": cpr_by_date,
        "skipped_anchor_rows": skipped_fc + skipped_cpr,
        "workbook_sha256": _file_sha256(path=workbook_path),
    }


def split_positive_negative(*, series: pd.Series) -> tuple[pd.Series, pd.Series]:
    return series.clip(lower=0.0), (-series).clip(lower=0.0)


def compute_kink_pieces(
    *,
    z_plus: pd.Series,
    z_minus: pd.Series,
    knot_z: pd.Series,
    valid_mask: pd.Series,
    tolerance: float,
) -> dict[str, pd.Series]:
    w_plus = np.minimum(z_plus, knot_z)
    x_plus = np.maximum(z_plus - knot_z, 0.0)
    w_minus = np.minimum(z_minus, knot_z)
    x_minus = np.maximum(z_minus - knot_z, 0.0)

    if bool(valid_mask.any()):
        err_plus = float(np.max(np.abs((w_plus + x_plus - z_plus).loc[valid_mask])))
        err_minus = float(np.max(np.abs((w_minus + x_minus - z_minus).loc[valid_mask])))
        stop_unless(
            check=max(err_plus, err_minus) <= tolerance,
            message=f"kink piece identity failed: err_plus={err_plus}, err_minus={err_minus}",
        )
    return {
        "Wplus": pd.Series(w_plus, index=z_plus.index, dtype=float),
        "Xplus": pd.Series(x_plus, index=z_plus.index, dtype=float),
        "Wminus": pd.Series(w_minus, index=z_minus.index, dtype=float),
        "Xminus": pd.Series(x_minus, index=z_minus.index, dtype=float),
    }


def compute_natural_cubic_spline(
    *,
    length: np.ndarray,
    internal_knots: list[float],
    num_columns: int,
) -> pd.DataFrame:
    basis = dmatrix(
        "cr(L, knots=knots)",
        {"L": np.asarray(length, dtype=float), "knots": list(internal_knots)},
        return_type="dataframe",
    ).drop(columns=["Intercept"])
    stop_unless(
        check=basis.shape[1] >= num_columns,
        message=f"spline basis has {basis.shape[1]} columns, need {num_columns}",
    )
    basis = basis.iloc[:, :num_columns].copy()
    basis.columns = [f"L_spline_{i + 1}" for i in range(num_columns)]
    return basis.reset_index(drop=True)


def compute_bartlett_lrv(*, values: np.ndarray, bandwidth: int) -> float:
    arr = np.asarray(values, dtype=float)
    stop_unless(
        check=arr.ndim == 1 and len(arr) > bandwidth >= 0 and bool(np.isfinite(arr).all()),
        message=f"invalid Bartlett LRV input: len={len(arr)}, bandwidth={bandwidth}",
    )
    centered = arr - float(np.mean(arr))
    n = len(centered)
    lrv = float(np.dot(centered, centered) / n)
    for lag in range(1, bandwidth + 1):
        weight = 1.0 - lag / (bandwidth + 1.0)
        lrv += 2.0 * weight * float(np.dot(centered[:-lag], centered[lag:]) / n)
    stop_unless(check=lrv > 0.0, message=f"non-positive Bartlett LRV: {lrv}")
    return lrv


def _wald_test(*, names: list[str], beta: np.ndarray, cov: np.ndarray, restriction: dict[str, float]) -> dict:
    index = {name: i for i, name in enumerate(names)}
    contrast = np.zeros(len(names), dtype=float)
    for term, weight in restriction.items():
        stop_unless(check=term in index, message=f"Wald restriction term missing from design: {term}")
        contrast[index[term]] = float(weight)
    variance = float(contrast @ cov @ contrast)
    difference = float(contrast @ beta)
    stop_unless(check=variance > 0.0, message=f"non-positive Wald variance for restriction {restriction}")
    stat = difference**2 / variance
    pvalue = float(stats.chi2.sf(stat, 1))
    return {"stat": stat, "df": 1, "p": pvalue}


def fit_s3_regression_suite(
    *,
    frame: pd.DataFrame,
    outcomes: list[str],
    kink_columns: list[str],
    spline_columns: list[str],
    controls: list[str],
    fixed_effects: list[str],
    cluster_column: str,
    absorb_tolerance: float,
    absorb_max_iter: int,
) -> dict:
    required_negative = ["Wminus", "Xminus"]
    for col in required_negative:
        stop_unless(
            check=col in kink_columns and bool((frame[col] > 0.0).any()),
            message=f"required negative-side kink term lacks positive support: {col}",
        )

    active_kink: list[str] = []
    omitted_zero_support: list[str] = []
    for col in kink_columns:
        if bool((frame[col] > 0.0).any()):
            active_kink.append(col)
        else:
            omitted_zero_support.append(col)

    terms = active_kink + list(spline_columns) + list(controls)
    fitted: dict[str, dict] = {}
    tests: dict[str, dict] = {}
    rows: list[dict] = []

    for outcome in outcomes:
        sample = frame.dropna(subset=terms + [outcome] + list(fixed_effects) + [cluster_column]).copy()
        stop_unless(
            check=len(sample) == len(frame),
            message=f"analysis sample dropped {len(frame) - len(sample)} rows with missing values for {outcome}",
        )
        absorbed, levels = absorb(
            sample,
            terms + [outcome],
            list(fixed_effects),
            tol=absorb_tolerance,
            max_iter=absorb_max_iter,
        )
        design = np.column_stack([np.ones(len(sample), dtype=float), absorbed[:, :-1]])
        outcome_values = absorbed[:, -1]
        estimated = ols_cluster(
            outcome_values,
            design,
            sample,
            list(fixed_effects),
            [cluster_column],
            levels,
        )
        names = ["const"] + terms
        beta = estimated["beta"]
        cov = estimated["cov"]
        fitted[outcome] = {
            "n": int(estimated["n"]),
            "dates": int(sample[cluster_column].nunique()),
            "clusters": int(estimated["clusters"]),
            "fe_levels": {col: int(lvl) for col, lvl in zip(fixed_effects, levels)},
            "names": names,
            "params": {name: float(val) for name, val in zip(names, beta)},
            "bse": {name: float(val) for name, val in zip(names, estimated["se"])},
            "tvalues": {name: float(val) for name, val in zip(names, estimated["t"])},
            "pvalues": {name: float(val) for name, val in zip(names, estimated["p"])},
        }
        tests[outcome] = {
            "within_zero": _wald_test(names=names, beta=beta, cov=cov, restriction={"Wminus": 1.0}),
            "extra_zero": _wald_test(names=names, beta=beta, cov=cov, restriction={"Xminus": 1.0}),
            "no_kink": _wald_test(names=names, beta=beta, cov=cov, restriction={"Wminus": 1.0, "Xminus": -1.0}),
        }
        for term in ["Wminus", "Xminus"]:
            rows.append(
                {
                    "outcome": outcome,
                    "term": term,
                    "estimate": fitted[outcome]["params"][term],
                    "se": fitted[outcome]["bse"][term],
                    "t": fitted[outcome]["tvalues"][term],
                    "p": fitted[outcome]["pvalues"][term],
                    "n": fitted[outcome]["n"],
                    "dates": fitted[outcome]["dates"],
                }
            )

    return {
        "n": int(len(frame)),
        "dates": int(frame[cluster_column].nunique()),
        "date_min": frame[cluster_column].min().date().isoformat(),
        "date_max": frame[cluster_column].max().date().isoformat(),
        "active_kink_terms": active_kink,
        "omitted_zero_support": omitted_zero_support,
        "support": {
            "xplus_rows": int((frame["Xplus"] > 0.0).sum()),
            "xplus_share": float((frame["Xplus"] > 0.0).mean()),
            "xminus_rows": int((frame["Xminus"] > 0.0).sum()),
            "xminus_share": float((frame["Xminus"] > 0.0).mean()),
            "xminus_dates": int(frame.loc[frame["Xminus"] > 0.0, cluster_column].nunique()),
        },
        "results": fitted,
        "kink_tests": tests,
        "coefficients": rows,
    }


def validate_config_and_load_bloomberg(*, config_path: Path, base_directory: Path | None = None) -> tuple[dict, dict]:
    resolved_config_path = Path(config_path).resolve()
    stop_unless(check=resolved_config_path.exists(), message=f"missing config file: {resolved_config_path}")
    loaded = json.loads(resolved_config_path.read_text(encoding="utf-8"))
    stop_unless(check=isinstance(loaded, dict), message="config must be a JSON object")

    for section in ("paths", "sample", "controls", "band_and_spline", "estimation", "validation"):
        stop_unless(check=section in loaded, message=f"config missing required section: {section}")

    root_dir = Path(base_directory).resolve() if base_directory is not None else ROOT_DIR
    paths_cfg = loaded["paths"]
    resolved_paths: dict[str, Path] = {}
    for key in (
        "bloomberg_workbook",
        "event_panel",
        "daily_controls",
        "fe_panel",
        "audited_panel",
        "baseline_parent",
        "baseline_regressors",
        "baseline_result",
        "spline_audit",
        "cumulative_output",
        "parent_output",
        "regressors_output",
        "result_output",
    ):
        raw_val = paths_cfg.get(key)
        stop_unless(
            check=isinstance(raw_val, str) and bool(raw_val.strip()),
            message=f"paths.{key} must be a non-empty string",
        )
        resolved_paths[key] = _resolve_path(base_directory=root_dir, raw_path=raw_val)

    for input_key in (
        "bloomberg_workbook",
        "event_panel",
        "daily_controls",
        "fe_panel",
        "audited_panel",
        "baseline_parent",
        "baseline_regressors",
        "baseline_result",
        "spline_audit",
    ):
        stop_unless(
            check=resolved_paths[input_key].exists(),
            message=f"missing required input file ({input_key}): {resolved_paths[input_key]}",
        )

    sheet_name = paths_cfg.get("bloomberg_sheet_name")
    stop_unless(
        check=isinstance(sheet_name, str) and bool(sheet_name.strip()),
        message="paths.bloomberg_sheet_name must be a non-empty string",
    )

    sample_cfg = loaded["sample"]
    p_start = _parse_iso_date(value=sample_cfg["parent_start_date"], field_name="sample.parent_start_date")
    p_end = _parse_iso_date(value=sample_cfg["parent_end_date"], field_name="sample.parent_end_date")
    lrv_start = _parse_iso_date(
        value=sample_cfg["daily_surprise_lrv_start_date"],
        field_name="sample.daily_surprise_lrv_start_date",
    )
    lrv_end = _parse_iso_date(
        value=sample_cfg["daily_surprise_lrv_end_date"],
        field_name="sample.daily_surprise_lrv_end_date",
    )
    max_h = sample_cfg["max_horizon_fixing_days"]
    stop_unless(check=p_start <= p_end, message="parent_start_date must be <= parent_end_date")
    stop_unless(check=lrv_start <= lrv_end, message="daily_surprise_lrv_start_date must be <= end_date")
    stop_unless(
        check=isinstance(max_h, int) and not isinstance(max_h, bool) and max_h > 0,
        message=f"max_horizon_fixing_days must be a positive integer: {max_h}",
    )

    controls_cfg = loaded["controls"]
    rolling_w = controls_cfg["rolling_window_fixing_days"]
    stop_unless(
        check=isinstance(rolling_w, int) and not isinstance(rolling_w, bool) and rolling_w >= 1,
        message=f"rolling_window_fixing_days must be positive int: {rolling_w}",
    )
    lbin_edges = [np.inf if edge is None else float(edge) for edge in controls_cfg["lbin_edges"]]
    lbin_labels = list(controls_cfg["lbin_labels"])
    stop_unless(
        check=len(lbin_edges) == len(lbin_labels) + 1 and all(lbin_edges[i] < lbin_edges[i + 1] for i in range(len(lbin_labels))),
        message="lbin_edges must be strictly increasing with len == len(lbin_labels) + 1",
    )

    band_cfg = loaded["band_and_spline"]
    bw = band_cfg["lrv_bartlett_bandwidth"]
    stop_unless(check=isinstance(bw, int) and not isinstance(bw, bool) and bw >= 0, message=f"invalid bandwidth: {bw}")
    primary_mult = float(band_cfg["primary_knot_multiplier"])
    stop_unless(check=primary_mult > 0.0, message=f"primary_knot_multiplier must be positive: {primary_mult}")
    sens_mults = [float(x) for x in band_cfg["knot_sensitivity_multipliers"]]
    stop_unless(check=len(sens_mults) > 0 and all(x > 0.0 for x in sens_mults), message="sensitivity multipliers must be positive")
    spline_knots = [float(x) for x in band_cfg["spline_internal_knots"]]
    stop_unless(
        check=len(spline_knots) >= 1 and all(spline_knots[i] < spline_knots[i + 1] for i in range(len(spline_knots) - 1)),
        message="spline_internal_knots must be strictly increasing",
    )
    spline_cols_n = band_cfg["spline_num_columns"]
    stop_unless(
        check=isinstance(spline_cols_n, int) and not isinstance(spline_cols_n, bool) and spline_cols_n >= 1,
        message=f"invalid spline_num_columns: {spline_cols_n}",
    )

    val_cfg = loaded["validation"]
    for tol_key in ("cpr_identity_tolerance", "kink_identity_tolerance", "spline_audit_tolerance", "revision_zero_tolerance"):
        tol_val = float(val_cfg[tol_key])
        stop_unless(check=tol_val > 0.0, message=f"validation.{tol_key} must be positive")

    bloomberg_data = load_bloomberg_consensus_xlsx(
        path=resolved_paths["bloomberg_workbook"],
        sheet_name=sheet_name,
    )

    validated = {
        "config_path": resolved_config_path,
        "loaded_config": loaded,
        "paths": resolved_paths,
        "bloomberg_sheet_name": sheet_name,
        "parent_start_date": p_start,
        "parent_end_date": p_end,
        "lrv_start_date": lrv_start,
        "lrv_end_date": lrv_end,
        "max_horizon_fixing_days": max_h,
        "rolling_window_fixing_days": rolling_w,
        "lbin_edges": lbin_edges,
        "lbin_labels": lbin_labels,
        "raw_controls": list(controls_cfg["raw_controls"]),
        "lrv_bartlett_bandwidth": bw,
        "primary_knot_multiplier": primary_mult,
        "knot_sensitivity_multipliers": sens_mults,
        "spline_internal_knots": spline_knots,
        "spline_num_columns": spline_cols_n,
        "outcomes": list(loaded["estimation"]["outcomes"]),
        "fixed_effects": list(loaded["estimation"]["fixed_effects"]),
        "cluster_column": str(loaded["estimation"]["cluster_column"]),
        "absorb_tolerance": float(loaded["estimation"]["absorb_tolerance"]),
        "absorb_max_iter": int(loaded["estimation"]["absorb_max_iter"]),
        "cpr_identity_tolerance": float(val_cfg["cpr_identity_tolerance"]),
        "kink_identity_tolerance": float(val_cfg["kink_identity_tolerance"]),
        "spline_audit_tolerance": float(val_cfg["spline_audit_tolerance"]),
        "revision_zero_tolerance": float(val_cfg["revision_zero_tolerance"]),
    }
    return validated, bloomberg_data


def build_cumulative_bloomberg_surprise(*, config: dict, bloomberg_data: dict) -> tuple[pd.DataFrame, dict]:
    source = pd.read_csv(
        config["paths"]["event_panel"],
        usecols=[
            "date",
            "company",
            "target_id",
            "horizon_fixing_days",
            "fixing_day_index",
            "previous_forecast_reset_fixing_day_index",
            "central_parity_usdcny",
        ],
        low_memory=False,
    )
    source["date"] = pd.to_datetime(source["date"])
    source = source.loc[source["horizon_fixing_days"].le(config["max_horizon_fixing_days"])].copy()
    stop_unless(
        check=not source.duplicated(PANEL_KEY).any(),
        message="event panel key is not unique after horizon filter",
    )

    calendar = (
        source[["date", "fixing_day_index", "central_parity_usdcny"]]
        .drop_duplicates(subset=["date", "fixing_day_index"])
        .sort_values("fixing_day_index")
        .rename(columns={"date": "fixing_date"})
        .reset_index(drop=True)
    )
    stop_unless(
        check=bool(calendar["fixing_date"].is_unique and calendar["fixing_day_index"].is_unique),
        message="fixing calendar is not unique",
    )
    stop_unless(
        check=bool(np.array_equal(calendar["fixing_day_index"].to_numpy(), np.arange(len(calendar)))),
        message="fixing_day_index is not contiguous 0..T-1",
    )

    cpr_by_date = bloomberg_data["cpr_by_date"]
    forecast_by_date = bloomberg_data["forecast_by_date"]
    cal_dates = calendar["fixing_date"].dt.date
    calendar["cnymusd"] = cal_dates.map(cpr_by_date)
    matched_cpr = calendar["cnymusd"].notna()
    cpr_diffs = (calendar.loc[matched_cpr, "cnymusd"] - calendar.loc[matched_cpr, "central_parity_usdcny"]).abs()
    max_cpr_diff = float(cpr_diffs.max()) if len(cpr_diffs) else 0.0
    stop_unless(
        check=max_cpr_diff <= config["cpr_identity_tolerance"],
        message=f"CNYMUSD differs from central_parity_usdcny: max_abs_diff={max_cpr_diff}",
    )

    lrv_start = config["lrv_start_date"]
    lrv_end = config["lrv_end_date"]
    in_window = cal_dates.map(lambda d: lrv_start <= d <= lrv_end)
    window_cal_dates = set(cal_dates.loc[in_window])
    window_bbg_dates = {d for d in forecast_by_date if lrv_start <= d <= lrv_end}
    missing_bbg_on_cal = sorted(window_cal_dates - window_bbg_dates)
    extra_bbg_off_cal = sorted(window_bbg_dates - window_cal_dates)
    stop_unless(
        check=not missing_bbg_on_cal,
        message=f"panel fixing dates in LRV window missing FCCNYFIX: {missing_bbg_on_cal[:5]}",
    )
    stop_unless(
        check=not extra_bbg_off_cal,
        message=f"FCCNYFIX dates in LRV window absent from panel calendar: {extra_bbg_off_cal[:5]}",
    )

    daily_df = bloomberg_data["daily_df"][["fixing_date", "bbg_surprise_log"]].copy()
    calendar = calendar.merge(daily_df, on="fixing_date", how="left", validate="one_to_one")

    values = calendar["bbg_surprise_log"].to_numpy(dtype=float)
    finite = np.isfinite(values)
    stop_unless(check=bool(finite.any()), message="no finite Bloomberg surprise values merged onto panel calendar")
    first = int(np.flatnonzero(finite)[0])
    prefix_sum = np.r_[0.0, np.cumsum(np.where(finite, values, 0.0))]
    prefix_obs = np.r_[0, np.cumsum(finite.astype(int))]

    current = source["fixing_day_index"].to_numpy(dtype=int)
    reset = source["previous_forecast_reset_fixing_day_index"].to_numpy(dtype=float)
    has_reset = np.isfinite(reset)
    reset_i = np.where(has_reset, reset, 0).astype(int)
    stop_unless(
        check=not bool((has_reset & ~((reset_i >= 0) & (reset_i < current))).any()),
        message="a reset index is not strictly before the observation index",
    )

    endpoint = current - 1
    expected_days = np.maximum(endpoint - reset_i, 0)
    positive = endpoint >= 0
    partial = np.zeros(len(source), dtype=float)
    observed = np.zeros(len(source), dtype=int)
    partial[positive] = prefix_sum[endpoint[positive] + 1] - prefix_sum[reset_i[positive] + 1]
    observed[positive] = prefix_obs[endpoint[positive] + 1] - prefix_obs[reset_i[positive] + 1]
    complete = has_reset & ((expected_days - observed) == 0) & (current >= first)

    out = source[PANEL_KEY].copy()
    out["cumulative_bbg_surprise_log"] = np.where(complete, partial, np.nan)
    out["cumulative_bbg_surprise_bp"] = out["cumulative_bbg_surprise_log"] * 10000.0

    audit = {
        "calendar_dates_total": int(len(calendar)),
        "calendar_span": [
            calendar["fixing_date"].min().date().isoformat(),
            calendar["fixing_date"].max().date().isoformat(),
        ],
        "calendar_dates_missing_cnymusd": [
            d.isoformat() for d in sorted(cal_dates.loc[~matched_cpr])
        ],
        "max_abs_diff_cnymusd_vs_central_parity": max_cpr_diff,
        "window_fixing_dates": int(len(window_cal_dates)),
        "window_bbg_dates": int(len(window_bbg_dates)),
        "window_missing_bbg_dates": len(missing_bbg_on_cal),
        "window_extra_bbg_dates": len(extra_bbg_off_cal),
        "first_bbg_calendar_date": calendar.loc[first, "fixing_date"].date().isoformat(),
        "first_bbg_calendar_index": first,
        "cumulative_rows_total": int(len(out)),
        "cumulative_rows_available": int(out["cumulative_bbg_surprise_bp"].notna().sum()),
        "skipped_anchor_rows": bloomberg_data["skipped_anchor_rows"],
        "bbg_forecast_count": len(forecast_by_date),
        "bbg_forecast_span": [min(forecast_by_date).isoformat(), max(forecast_by_date).isoformat()],
        "bbg_cpr_count": len(cpr_by_date),
        "bbg_cpr_span": [min(cpr_by_date).isoformat(), max(cpr_by_date).isoformat()],
    }
    return out, audit


def build_raw_parent_bloomberg(
    *,
    config: dict,
    bloomberg_data: dict,
    cumulative_panel: pd.DataFrame,
) -> tuple[pd.DataFrame, dict]:
    audited = pd.read_csv(
        config["paths"]["audited_panel"],
        usecols=[
            "date",
            "company",
            "target_id",
            "forecast_level",
            "forecast_level_prior_audited",
            "revision_level_audited",
            "revision_event_audited",
            "horizon_fixing_days",
        ],
    )
    audited["date"] = pd.to_datetime(audited["date"])
    p_start = pd.Timestamp(config["parent_start_date"])
    p_end = pd.Timestamp(config["parent_end_date"])
    audited = audited[(audited["date"] >= p_start) & (audited["date"] <= p_end)].copy()
    audited = audited[audited["horizon_fixing_days"] <= config["max_horizon_fixing_days"]].copy()
    audited = audited[audited["forecast_level"].notna() & audited["forecast_level_prior_audited"].notna()].copy()
    audited = audited[(audited["forecast_level"] > 0.0) & (audited["forecast_level_prior_audited"] > 0.0)].copy()

    audited["Y"] = 10000.0 * (np.log(audited["forecast_level"]) - np.log(audited["forecast_level_prior_audited"]))
    audited["D"] = (audited["Y"].abs() > config["revision_zero_tolerance"]).astype(int)
    audited["Du"] = (audited["Y"] > 0.0).astype(int)
    audited["Dd"] = (audited["Y"] < 0.0).astype(int)

    fe = pd.read_csv(
        config["paths"]["fe_panel"],
        usecols=[
            "date",
            "company",
            "target_id",
            "decision_quarter",
            "horizon_month_21d",
            "pre_revision_consensus_gap_log",
            "px_close_1d_volatility_20d_lag1_fixing_day",
            "fixing_days_since_previous_forecast_reset",
        ],
    )
    fe["date"] = pd.to_datetime(fe["date"])
    stop_unless(check=not fe.duplicated(PANEL_KEY).any(), message="duplicate FE panel keys")
    fe = fe.rename(columns={"fixing_days_since_previous_forecast_reset": "L"})

    panel = audited.merge(fe, on=PANEL_KEY, how="left", validate="one_to_one")
    panel["horizon_bin"] = panel["horizon_month_21d"]
    miss_h = panel["horizon_bin"].isna()
    panel.loc[miss_h, "horizon_bin"] = np.ceil(panel.loc[miss_h, "horizon_fixing_days"] / 21.0)

    stop_unless(check=not cumulative_panel.duplicated(PANEL_KEY).any(), message="duplicate cumulative panel keys")
    panel = panel.merge(
        cumulative_panel[PANEL_KEY + ["cumulative_bbg_surprise_bp"]],
        on=PANEL_KEY,
        how="left",
        validate="one_to_one",
    )
    panel["Zcum"] = panel["cumulative_bbg_surprise_bp"] / 100.0
    panel["Zcumplus"], panel["Zcumminus"] = split_positive_negative(series=panel["Zcum"])

    cal = fe[["date"]].drop_duplicates().sort_values("date").reset_index(drop=True)
    daily_bbg = (
        bloomberg_data["daily_df"][["fixing_date", "bbg_surprise_bp"]]
        .rename(columns={"fixing_date": "date"})
        .drop_duplicates("date")
    )
    cal = cal.merge(daily_bbg, on="date", how="left", validate="one_to_one")

    controls = pd.read_csv(
        config["paths"]["daily_controls"],
        usecols=["date", "market_daily_log_change", "basket_log_change"],
    )
    controls["date"] = pd.to_datetime(controls["date"])
    cal = cal.merge(controls, on="date", how="left", validate="one_to_one").sort_values("date").reset_index(drop=True)

    window = config["rolling_window_fixing_days"]
    cal["bbg_missing"] = cal["bbg_surprise_bp"].isna()
    cal["mkt_missing"] = cal["market_daily_log_change"].isna()
    cal["bsk_missing"] = cal["basket_log_change"].isna()
    cal["bsk_filled"] = cal["basket_log_change"].fillna(0.0)
    cal["Zdaily"] = cal["bbg_surprise_bp"].shift(1) / 100.0
    cal["Zdailyplus"], cal["Zdailyminus"] = split_positive_negative(series=cal["Zdaily"])
    cal["mkt21"] = cal["market_daily_log_change"].rolling(window, min_periods=window).sum().shift(1)
    cal["bsk21"] = cal["bsk_filled"].rolling(window, min_periods=window).sum().shift(1)
    cal["bsk_missing_days"] = cal["bsk_missing"].rolling(window, min_periods=window).sum().shift(1)
    cal["mkt_missing_days"] = cal["mkt_missing"].rolling(window, min_periods=window).sum().shift(1)
    cal["bbg_missing_days"] = cal["bbg_missing"].rolling(window, min_periods=window).sum().shift(1)

    panel = panel.merge(
        cal[
            [
                "date",
                "Zdaily",
                "Zdailyplus",
                "Zdailyminus",
                "mkt21",
                "bsk21",
                "bsk_missing_days",
                "mkt_missing_days",
                "bbg_missing_days",
            ]
        ],
        on="date",
        how="left",
        validate="many_to_one",
    )

    panel["R21"] = panel["mkt21"] * 100.0
    panel["Rplus"], panel["Rminus"] = split_positive_negative(series=panel["R21"])
    panel["B21"] = panel["bsk21"] * 100.0
    panel["Bplus"], panel["Bminus"] = split_positive_negative(series=panel["B21"])
    panel["G"] = panel["pre_revision_consensus_gap_log"] * 100.0
    panel["Gplus"], panel["Gminus"] = split_positive_negative(series=panel["G"])
    panel["prior_log"] = np.log(panel["forecast_level_prior_audited"])
    panel["Lbin"] = pd.cut(panel["L"], bins=config["lbin_edges"], labels=config["lbin_labels"], right=True)

    unique_vol = panel.drop_duplicates("date")[["date", "px_close_1d_volatility_20d_lag1_fixing_day"]].dropna()
    vol_mean = float(unique_vol["px_close_1d_volatility_20d_lag1_fixing_day"].mean())
    vol_sd = float(unique_vol["px_close_1d_volatility_20d_lag1_fixing_day"].std(ddof=0))
    stop_unless(check=vol_sd > 0.0, message="volatility standard deviation must be strictly positive")
    panel["vol_z"] = (panel["px_close_1d_volatility_20d_lag1_fixing_day"] - vol_mean) / vol_sd

    panel["basket_zero_filled"] = panel["bsk_missing_days"] > 0
    panel["base_sample"] = (
        panel["Zcum"].notna()
        & panel["G"].notna()
        & panel["prior_log"].notna()
        & panel["vol_z"].notna()
        & panel["R21"].notna()
        & panel["B21"].notna()
    )
    panel["lbin_ok"] = panel["Lbin"].notna()
    panel["zdaily_ok"] = panel["Zdaily"].notna()
    panel["common_sample"] = panel["base_sample"] & panel["lbin_ok"] & panel["zdaily_ok"]

    keep = [
        "date",
        "company",
        "target_id",
        "decision_quarter",
        "horizon_bin",
        "horizon_fixing_days",
        "Y",
        "D",
        "Du",
        "Dd",
        "prior_log",
        "Zcum",
        "Zcumplus",
        "Zcumminus",
        "Zdaily",
        "Zdailyplus",
        "Zdailyminus",
        "L",
        "Lbin",
        "G",
        "Gplus",
        "Gminus",
        "R21",
        "Rplus",
        "Rminus",
        "B21",
        "Bplus",
        "Bminus",
        "vol_z",
        "basket_zero_filled",
        "bsk_missing_days",
        "mkt_missing_days",
        "bbg_missing_days",
        "base_sample",
        "lbin_ok",
        "zdaily_ok",
        "common_sample",
    ]
    panel = panel[keep].sort_values(PANEL_KEY).reset_index(drop=True)

    analysis = panel[panel["base_sample"] & panel["lbin_ok"]]
    described = analysis["Zcum"].describe(percentiles=[0.05, 0.5, 0.95])
    audit = {
        "parent_rows": int(len(panel)),
        "base_rows": int(panel["base_sample"].sum()),
        "analysis_rows": int(len(analysis)),
        "analysis_dates": int(analysis["date"].nunique()),
        "analysis_span": [
            analysis["date"].min().date().isoformat(),
            analysis["date"].max().date().isoformat(),
        ],
        "common_rows": int(panel["common_sample"].sum()),
        "du_events": int(analysis["Du"].sum()),
        "dd_events": int(analysis["Dd"].sum()),
        "any_revision_events": int(analysis["D"].sum()),
        "parent_l_bounds": [float(panel["L"].min()), float(panel["L"].max())],
        "analysis_l_bounds": [float(analysis["L"].min()), float(analysis["L"].max())],
        "vol_mean": vol_mean,
        "vol_sd": vol_sd,
        "zcum_analysis_summary": {
            "count": float(described["count"]),
            "mean": float(described["mean"]),
            "std": float(described["std"]),
            "min": float(described["min"]),
            "p05": float(described["5%"]),
            "p50": float(described["50%"]),
            "p95": float(described["95%"]),
            "max": float(described["max"]),
        },
    }
    return panel, audit


def build_kink_and_spline_regressors(
    *,
    config: dict,
    bloomberg_data: dict,
    parent_panel: pd.DataFrame,
) -> tuple[pd.DataFrame, dict]:
    knots = config["spline_internal_knots"]
    num_spline = config["spline_num_columns"]

    recorded_spline = pd.read_csv(config["paths"]["spline_audit"])
    audit_basis = compute_natural_cubic_spline(
        length=recorded_spline["L"].to_numpy(dtype=float),
        internal_knots=knots,
        num_columns=num_spline,
    )
    max_spline_gap = 0.0
    for col in audit_basis.columns:
        gap = float(np.max(np.abs(audit_basis[col].to_numpy(dtype=float) - recorded_spline[col].to_numpy(dtype=float))))
        max_spline_gap = max(max_spline_gap, gap)
        stop_unless(
            check=gap <= config["spline_audit_tolerance"],
            message=f"spline audit mismatch on {col}: max_abs={gap}",
        )

    daily_df = bloomberg_data["daily_df"]
    lrv_start = pd.Timestamp(config["lrv_start_date"])
    lrv_end = pd.Timestamp(config["lrv_end_date"])
    lrv_slice = daily_df[(daily_df["fixing_date"] >= lrv_start) & (daily_df["fixing_date"] <= lrv_end)].dropna(
        subset=["bbg_surprise_bp"]
    )
    daily_vals = lrv_slice["bbg_surprise_bp"].to_numpy(dtype=float)
    sd_bp = float(daily_vals.std(ddof=1))
    lrv = compute_bartlett_lrv(values=daily_vals, bandwidth=config["lrv_bartlett_bandwidth"])
    sigma_lr_bp = float(math.sqrt(lrv))
    sigma_lr_100bp = sigma_lr_bp / 100.0

    stop_unless(check=not parent_panel.duplicated(PANEL_KEY).any(), message="parent_panel key is not unique")
    frame = parent_panel[
        PANEL_KEY + ["L", "Lbin", "Zcum", "Zcumplus", "Zcumminus", "base_sample", "lbin_ok"]
    ].copy()
    frame["m"] = frame["L"] - 1.0
    primary_mult = config["primary_knot_multiplier"]
    frame["knot_z"] = primary_mult * sigma_lr_100bp * np.sqrt(frame["m"])
    for mult in config["knot_sensitivity_multipliers"]:
        label = str(int(round(mult * 100)))
        frame[f"knot_z_{label}"] = mult * sigma_lr_100bp * np.sqrt(frame["m"])

    frame["Zplus"], frame["Zminus"] = split_positive_negative(series=frame["Zcum"])
    frame["analysis_sample"] = frame["base_sample"].astype(bool) & frame["lbin_ok"].astype(bool)

    pieces = compute_kink_pieces(
        z_plus=frame["Zplus"],
        z_minus=frame["Zminus"],
        knot_z=frame["knot_z"],
        valid_mask=frame["analysis_sample"],
        tolerance=config["kink_identity_tolerance"],
    )
    for name, values in pieces.items():
        frame[name] = values

    for label in config["lbin_labels"]:
        frame[f"Lbin_{label}"] = (frame["Lbin"].astype(str) == label).astype(int)

    valid_l = frame["L"].notna()
    basis = compute_natural_cubic_spline(
        length=frame.loc[valid_l, "L"].to_numpy(dtype=float),
        internal_knots=knots,
        num_columns=num_spline,
    )
    basis_full = pd.DataFrame(np.nan, index=frame.index, columns=basis.columns)
    basis_full.loc[valid_l, :] = basis.to_numpy()
    frame = pd.concat([frame.reset_index(drop=True), basis_full.reset_index(drop=True)], axis=1)

    analysis = frame[frame["analysis_sample"]]
    needed = ["L", "Zcum", "Zplus", "Zminus", "knot_z", "Wplus", "Xplus", "Wminus", "Xminus"]
    stop_unless(
        check=not bool(analysis[needed].isna().any().any()),
        message="analysis sample contains missing regressor inputs",
    )
    knot_err = float(np.max(np.abs(analysis["knot_z"] - primary_mult * sigma_lr_100bp * np.sqrt(analysis["m"]))))
    stop_unless(check=knot_err <= config["kink_identity_tolerance"], message=f"knot_z error: {knot_err}")

    spline_cols = list(basis.columns)
    spline_arr = analysis[spline_cols].to_numpy(dtype=float)
    stop_unless(check=bool(np.isfinite(spline_arr).all()), message="non-finite spline basis on analysis sample")
    rank = int(np.linalg.matrix_rank(np.column_stack([np.ones(len(analysis)), spline_arr])))
    stop_unless(
        check=rank == len(spline_cols) + 1,
        message=f"spline design rank {rank} != {len(spline_cols) + 1}",
    )

    pos_m = analysis[analysis["m"] > 0.0]
    max_zplus_ratio = float((pos_m["Zplus"] / np.sqrt(pos_m["m"])).max())
    max_zminus_ratio = float((pos_m["Zminus"] / np.sqrt(pos_m["m"])).max())

    sensitivity_cols = [f"knot_z_{int(round(mult * 100))}" for mult in config["knot_sensitivity_multipliers"]]
    keep = (
        PANEL_KEY
        + [
            "base_sample",
            "lbin_ok",
            "analysis_sample",
            "L",
            "Lbin",
            "m",
            "Zcum",
            "Zcumplus",
            "Zcumminus",
            "Zplus",
            "Zminus",
            "knot_z",
        ]
        + sensitivity_cols
        + ["Wplus", "Xplus", "Wminus", "Xminus"]
        + [f"Lbin_{label}" for label in config["lbin_labels"]]
        + spline_cols
    )
    out = frame[keep].copy()

    audit = {
        "sigma": {
            "sample_span": [lrv_slice["fixing_date"].min().date().isoformat(), lrv_slice["fixing_date"].max().date().isoformat()],
            "n_days": int(len(daily_vals)),
            "mean_bp": float(daily_vals.mean()),
            "sd_bp": sd_bp,
            "lrv_bartlett_bandwidth": config["lrv_bartlett_bandwidth"],
            "lrv_bp2": lrv,
            "lrv_multiplier": float(lrv / sd_bp**2),
            "sigma_lr_bp": sigma_lr_bp,
            "primary_band_coeff_100bp": float(primary_mult * sigma_lr_100bp),
        },
        "spline_audit_max_abs_diff": max_spline_gap,
        "spline_boundary_knots_parent": [float(frame.loc[valid_l, "L"].min()), float(frame.loc[valid_l, "L"].max())],
        "spline_l_range_analysis": [float(analysis["L"].min()), float(analysis["L"].max())],
        "analysis_rows": int(len(analysis)),
        "analysis_dates": int(analysis["date"].nunique()),
        "xplus_rows": int((analysis["Xplus"] > 0.0).sum()),
        "xminus_rows": int((analysis["Xminus"] > 0.0).sum()),
        "xminus_share": float((analysis["Xminus"] > 0.0).mean()),
        "max_zplus_over_sqrt_m_100bp": max_zplus_ratio,
        "max_zplus_in_sigma_lr": float(max_zplus_ratio / sigma_lr_100bp),
        "max_zminus_over_sqrt_m_100bp": max_zminus_ratio,
        "max_zminus_in_sigma_lr": float(max_zminus_ratio / sigma_lr_100bp),
    }
    return out, audit


def estimate_s3_bloomberg_suite(
    *,
    config: dict,
    parent_panel: pd.DataFrame,
    regressors_panel: pd.DataFrame,
    daily_audit: dict,
    parent_audit: dict,
    regressor_audit: dict,
) -> dict:
    controls = config["raw_controls"]
    spline_cols = [f"L_spline_{i + 1}" for i in range(config["spline_num_columns"])]
    kink_cols = ["Wplus", "Xplus", "Wminus", "Xminus"]
    outcomes = config["outcomes"]
    fe_cols = config["fixed_effects"]
    cluster_col = config["cluster_column"]

    parent_select = list(dict.fromkeys(PANEL_KEY + fe_cols + ["Du", "Dd"] + controls))
    merged = parent_panel[parent_select].merge(
        regressors_panel, on=PANEL_KEY, how="left", validate="one_to_one"
    )
    stop_unless(check=not bool(merged["analysis_sample"].isna().any()), message="regressor merge lost rows")
    analysis = merged[merged["analysis_sample"].astype(bool)].copy().reset_index(drop=True)
    analysis["Dminus"] = analysis["Du"] - analysis["Dd"]

    primary = fit_s3_regression_suite(
        frame=analysis,
        outcomes=outcomes,
        kink_columns=kink_cols,
        spline_columns=spline_cols,
        controls=controls,
        fixed_effects=fe_cols,
        cluster_column=cluster_col,
        absorb_tolerance=config["absorb_tolerance"],
        absorb_max_iter=config["absorb_max_iter"],
    )

    sensitivity: dict[str, dict] = {}
    for mult in config["knot_sensitivity_multipliers"]:
        label = str(int(round(mult * 100)))
        knot_col = f"knot_z_{label}"
        sens_frame = analysis.copy()
        pieces = compute_kink_pieces(
            z_plus=sens_frame["Zplus"],
            z_minus=sens_frame["Zminus"],
            knot_z=sens_frame[knot_col],
            valid_mask=pd.Series(True, index=sens_frame.index),
            tolerance=config["kink_identity_tolerance"],
        )
        for name, values in pieces.items():
            sens_frame[name] = values
        sensitivity[f"{mult:.2f}"] = fit_s3_regression_suite(
            frame=sens_frame,
            outcomes=outcomes,
            kink_columns=kink_cols,
            spline_columns=spline_cols,
            controls=controls,
            fixed_effects=fe_cols,
            cluster_column=cluster_col,
            absorb_tolerance=config["absorb_tolerance"],
            absorb_max_iter=config["absorb_max_iter"],
        )

    baseline_parent = pd.read_csv(
        config["paths"]["baseline_parent"],
        usecols=parent_select,
        parse_dates=["date"],
    )
    baseline_reg = pd.read_csv(config["paths"]["baseline_regressors"], parse_dates=["date"])
    baseline_merged = baseline_parent.merge(baseline_reg, on=PANEL_KEY, how="left", validate="one_to_one")
    baseline_valid = baseline_merged[baseline_merged["analysis_sample"].astype(bool)].copy()
    baseline_valid["Dminus"] = baseline_valid["Du"] - baseline_valid["Dd"]

    bbg_keys = analysis[PANEL_KEY].copy()
    baseline_matched = baseline_valid.merge(bbg_keys, on=PANEL_KEY, how="inner", validate="one_to_one").reset_index(drop=True)
    bbg_matched = analysis.merge(baseline_matched[PANEL_KEY], on=PANEL_KEY, how="inner", validate="one_to_one").reset_index(drop=True)
    stop_unless(
        check=len(baseline_matched) == len(bbg_matched) and len(baseline_matched) > 0,
        message="matched-sample intersection alignment failed",
    )

    matched_baseline_s3 = fit_s3_regression_suite(
        frame=baseline_matched,
        outcomes=outcomes,
        kink_columns=kink_cols,
        spline_columns=spline_cols,
        controls=controls,
        fixed_effects=fe_cols,
        cluster_column=cluster_col,
        absorb_tolerance=config["absorb_tolerance"],
        absorb_max_iter=config["absorb_max_iter"],
    )
    matched_bbg_s3 = fit_s3_regression_suite(
        frame=bbg_matched,
        outcomes=outcomes,
        kink_columns=kink_cols,
        spline_columns=spline_cols,
        controls=controls,
        fixed_effects=fe_cols,
        cluster_column=cluster_col,
        absorb_tolerance=config["absorb_tolerance"],
        absorb_max_iter=config["absorb_max_iter"],
    )

    full_baseline_saved = json.loads(config["paths"]["baseline_result"].read_text(encoding="utf-8"))

    return {
        "spec_id": config["loaded_config"]["spec_id"],
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "config": config["loaded_config"],
        "audits": {
            "daily_and_cumulative": daily_audit,
            "parent": parent_audit,
            "regressors": regressor_audit,
            "matched_intersection_rows": int(len(bbg_matched)),
            "bbg_only_rows_not_in_baseline": int(len(analysis) - len(bbg_matched)),
        },
        "primary": primary,
        "sensitivity": sensitivity,
        "benchmarks": {
            "full_sample_baseline_s3_raw": {
                "n": full_baseline_saved["n"],
                "dates": full_baseline_saved["dates"],
                "results": full_baseline_saved["results"],
                "kink_tests": full_baseline_saved["kink_tests"],
            },
            "matched_sample_baseline_s3_raw": matched_baseline_s3,
            "matched_sample_bloomberg_s3_raw": matched_bbg_s3,
        },
    }


def save_s3_bloomberg_artifacts(
    *,
    config: dict,
    cumulative_panel: pd.DataFrame,
    parent_panel: pd.DataFrame,
    regressors_panel: pd.DataFrame,
    results_payload: dict,
) -> dict:
    for out_key in ("cumulative_output", "parent_output", "regressors_output", "result_output"):
        config["paths"][out_key].parent.mkdir(parents=True, exist_ok=True)

    cumulative_panel.to_csv(
        config["paths"]["cumulative_output"],
        index=False,
        compression={"method": "gzip", "mtime": 0},
        date_format="%Y-%m-%d",
    )
    parent_panel.to_csv(
        config["paths"]["parent_output"],
        index=False,
        compression={"method": "gzip", "mtime": 0},
        date_format="%Y-%m-%d",
    )
    regressors_panel.to_csv(
        config["paths"]["regressors_output"],
        index=False,
        compression={"method": "gzip", "mtime": 0},
        date_format="%Y-%m-%d",
    )
    config["paths"]["result_output"].write_text(
        json.dumps(results_payload, indent=2) + "\n",
        encoding="utf-8",
    )
    return results_payload


def run_s3_bloomberg_surprise(
    *,
    config_path: Path = DEFAULT_CONFIG_PATH,
    base_directory: Path | None = None,
) -> dict:
    config, bloomberg_data = validate_config_and_load_bloomberg(
        config_path=config_path,
        base_directory=base_directory,
    )
    cumulative_panel, daily_audit = build_cumulative_bloomberg_surprise(
        config=config,
        bloomberg_data=bloomberg_data,
    )
    parent_panel, parent_audit = build_raw_parent_bloomberg(
        config=config,
        bloomberg_data=bloomberg_data,
        cumulative_panel=cumulative_panel,
    )
    regressors_panel, regressor_audit = build_kink_and_spline_regressors(
        config=config,
        bloomberg_data=bloomberg_data,
        parent_panel=parent_panel,
    )
    results_payload = estimate_s3_bloomberg_suite(
        config=config,
        parent_panel=parent_panel,
        regressors_panel=regressors_panel,
        daily_audit=daily_audit,
        parent_audit=parent_audit,
        regressor_audit=regressor_audit,
    )
    return save_s3_bloomberg_artifacts(
        config=config,
        cumulative_panel=cumulative_panel,
        parent_panel=parent_panel,
        regressors_panel=regressors_panel,
        results_payload=results_payload,
    )


def main() -> None:
    payload = run_s3_bloomberg_surprise(config_path=DEFAULT_CONFIG_PATH)
    primary = payload["primary"]
    sigma = payload["audits"]["regressors"]["sigma"]
    summary = {
        "n": primary["n"],
        "dates": primary["dates"],
        "span": [primary["date_min"], primary["date_max"]],
        "sigma_lr_bp": sigma["sigma_lr_bp"],
        "lrv_multiplier": sigma["lrv_multiplier"],
        "xplus_rows": primary["support"]["xplus_rows"],
        "xminus_rows": primary["support"]["xminus_rows"],
        "xminus_share": primary["support"]["xminus_share"],
        "omitted_zero_support": primary["omitted_zero_support"],
        "Du_Wminus": primary["results"]["Du"]["params"]["Wminus"],
        "Du_Xminus": primary["results"]["Du"]["params"]["Xminus"],
        "Du_Xminus_t": primary["results"]["Du"]["tvalues"]["Xminus"],
        "Du_Xminus_p": primary["results"]["Du"]["pvalues"]["Xminus"],
        "Du_kink_p": primary["kink_tests"]["Du"]["no_kink"]["p"],
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
