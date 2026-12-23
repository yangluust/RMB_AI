from __future__ import annotations

import csv
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import statistics
from typing import Any

import openpyxl
import yaml


class CheckFailed(ValueError):
    """Raised when an input, alignment, or verification check fails."""


def stop_unless(*, check: bool, message: str) -> None:
    if not check:
        raise CheckFailed(message)


def previous_weekday(*, trade_date: date) -> date:
    current = trade_date - timedelta(days=1)
    while current.weekday() >= 5:
        current -= timedelta(days=1)
    return current


def compute_pearson_correlation(*, xs: list[float], ys: list[float]) -> float:
    stop_unless(check=len(xs) == len(ys) and len(xs) >= 2, message="correlation requires equal-length series with N >= 2")
    mean_x = sum(xs) / len(xs)
    mean_y = sum(ys) / len(ys)
    s_xx = sum((x - mean_x) ** 2 for x in xs)
    s_yy = sum((y - mean_y) ** 2 for y in ys)
    stop_unless(check=s_xx > 0.0 and s_yy > 0.0, message="zero variance in correlation")
    s_xy = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys, strict=True))
    return s_xy / math.sqrt(s_xx * s_yy)


def _file_sha256(*, path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _resolve_path(*, base_directory: Path, raw_path: str) -> Path:
    candidate = Path(raw_path)
    return candidate if candidate.is_absolute() else (base_directory / candidate).resolve()


def _parse_iso_date(*, value: Any, field_name: str) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    stop_unless(check=isinstance(value, str), message=f"{field_name} must be an ISO date string")
    try:
        return date.fromisoformat(value.strip())
    except ValueError as exc:
        raise CheckFailed(f"invalid ISO date for {field_name}: {value!r}") from exc


def _try_parse_date(*, value: Any) -> date | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text or text.startswith("#"):
            return None
        for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y", "%d/%m/%Y"):
            try:
                return datetime.strptime(text, fmt).date()
            except ValueError:
                continue
    return None


def _parse_optional_positive_float(*, value: Any, field_name: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, str):
        text = value.strip()
        if text == "":
            return None
        try:
            parsed = float(text)
        except ValueError as exc:
            raise CheckFailed(f"non-numeric value for {field_name}: {value!r}") from exc
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        parsed = float(value)
    else:
        raise CheckFailed(f"unsupported value type for {field_name}: {value!r}")
    stop_unless(check=math.isfinite(parsed) and parsed > 0.0, message=f"non-positive quote for {field_name}: {parsed}")
    return parsed


def _is_non_negative_int(*, value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def validate_alignment_config(
    *,
    config_path: str | Path,
    base_directory: str | Path | None = None,
    cleaned_directory_override: str | Path | None = None,
) -> tuple[dict[str, Any], dict[str, str]]:
    resolved_config_path = Path(config_path).resolve()
    stop_unless(check=resolved_config_path.exists(), message=f"missing config file: {resolved_config_path}")
    with resolved_config_path.open("r", encoding="utf-8") as handle:
        loaded_config = yaml.safe_load(handle)
    stop_unless(check=isinstance(loaded_config, dict), message="config must be a YAML mapping")

    for section in ("paths", "source", "series", "output"):
        stop_unless(check=section in loaded_config, message=f"config missing required section: {section}")

    root_dir = (
        Path(base_directory).resolve()
        if base_directory is not None
        else resolved_config_path.parent.parent
    )

    paths_cfg = loaded_config["paths"]
    stop_unless(check=isinstance(paths_cfg, dict), message="paths section must be a mapping")
    for key in ("source_workbook", "cleaned_directory"):
        stop_unless(
            check=isinstance(paths_cfg.get(key), str) and bool(paths_cfg[key].strip()),
            message=f"paths.{key} must be a non-empty string",
        )

    source_workbook = _resolve_path(base_directory=root_dir, raw_path=paths_cfg["source_workbook"])
    stop_unless(check=source_workbook.exists(), message=f"missing source_workbook: {source_workbook}")

    cleaned_directory = (
        Path(cleaned_directory_override).resolve()
        if cleaned_directory_override is not None
        else _resolve_path(base_directory=root_dir, raw_path=paths_cfg["cleaned_directory"])
    )

    ref_raw = paths_cfg.get("reference_clock_csv")
    reference_clock_csv: Path | None = None
    if ref_raw is not None:
        stop_unless(
            check=isinstance(ref_raw, str) and bool(ref_raw.strip()),
            message="paths.reference_clock_csv must be null or a non-empty string",
        )
        reference_clock_csv = _resolve_path(base_directory=root_dir, raw_path=ref_raw)
        stop_unless(check=reference_clock_csv.exists(), message=f"missing reference_clock_csv: {reference_clock_csv}")

    source_cfg = loaded_config["source"]
    stop_unless(check=isinstance(source_cfg, dict), message="source section must be a mapping")
    sheet_name = source_cfg.get("sheet_name")
    header_row = source_cfg.get("header_row")
    stop_unless(
        check=isinstance(sheet_name, str) and bool(sheet_name.strip()),
        message="source.sheet_name must be a non-empty string",
    )
    stop_unless(
        check=_is_non_negative_int(value=header_row),
        message="source.header_row must be a non-negative integer",
    )

    series_raw = loaded_config["series"]
    stop_unless(check=isinstance(series_raw, list) and len(series_raw) >= 1, message="series must be a non-empty list")
    series_specs: list[dict[str, Any]] = []
    seen_names: set[str] = set()
    for idx, entry in enumerate(series_raw, start=1):
        stop_unless(check=isinstance(entry, dict), message=f"series[{idx}] must be a mapping")
        name = entry.get("name")
        d_col = entry.get("date_column")
        v_col = entry.get("value_column")
        stop_unless(check=isinstance(name, str) and bool(name.strip()), message=f"series[{idx}].name must be non-empty")
        name = name.strip()
        stop_unless(check=name not in seen_names, message=f"duplicate series name: {name}")
        stop_unless(check=_is_non_negative_int(value=d_col), message=f"series[{idx}].date_column must be int >= 0")
        stop_unless(check=_is_non_negative_int(value=v_col), message=f"series[{idx}].value_column must be int >= 0")
        stop_unless(check=d_col != v_col, message=f"series[{idx}] date_column equals value_column ({d_col})")
        seen_names.add(name)
        series_specs.append({"name": name, "date_column": d_col, "value_column": v_col})

    spread_raw = loaded_config.get("spread")
    spread_cfg: dict[str, str] | None = None
    if spread_raw is not None:
        stop_unless(check=isinstance(spread_raw, dict), message="spread must be null or a mapping")
        off_name = spread_raw.get("offshore_series")
        on_name = spread_raw.get("onshore_series")
        stop_unless(check=off_name in seen_names, message=f"spread.offshore_series not in series: {off_name!r}")
        stop_unless(check=on_name in seen_names, message=f"spread.onshore_series not in series: {on_name!r}")
        stop_unless(check=off_name != on_name, message="spread.offshore_series and onshore_series must be distinct")
        spread_cfg = {"offshore_series": off_name, "onshore_series": on_name}

    verification_cfg: dict[str, Any] | None = None
    if reference_clock_csv is not None:
        ver_raw = loaded_config.get("verification")
        stop_unless(
            check=isinstance(ver_raw, dict),
            message="verification section is required when paths.reference_clock_csv is configured",
        )
        ver_series = ver_raw.get("series_name")
        stop_unless(check=ver_series in seen_names, message=f"verification.series_name not in series: {ver_series!r}")
        ref_date_col = ver_raw.get("reference_date_column")
        ref_val_col = ver_raw.get("reference_value_column")
        stop_unless(
            check=isinstance(ref_date_col, str) and bool(ref_date_col.strip()),
            message="verification.reference_date_column must be a non-empty string",
        )
        stop_unless(
            check=isinstance(ref_val_col, str) and bool(ref_val_col.strip()),
            message="verification.reference_value_column must be a non-empty string",
        )
        start_d = _parse_iso_date(value=ver_raw.get("start_date"), field_name="verification.start_date")
        end_d = _parse_iso_date(value=ver_raw.get("end_date"), field_name="verification.end_date")
        stop_unless(check=start_d <= end_d, message="verification.start_date must be <= verification.end_date")
        for key in ("max_mae_pips", "max_abs_diff_pips", "max_holiday_gap_diff_pips"):
            val = ver_raw.get(key)
            stop_unless(
                check=isinstance(val, (int, float)) and not isinstance(val, bool) and float(val) > 0.0,
                message=f"verification.{key} must be positive",
            )
        min_corr = ver_raw.get("min_daily_change_corr")
        stop_unless(
            check=isinstance(min_corr, (int, float)) and not isinstance(min_corr, bool) and 0.0 < float(min_corr) < 1.0,
            message="verification.min_daily_change_corr must lie in (0, 1)",
        )
        verification_cfg = {
            "series_name": ver_series,
            "reference_date_column": ref_date_col.strip(),
            "reference_value_column": ref_val_col.strip(),
            "start_date": start_d,
            "end_date": end_d,
            "max_mae_pips": float(ver_raw["max_mae_pips"]),
            "max_abs_diff_pips": float(ver_raw["max_abs_diff_pips"]),
            "max_holiday_gap_diff_pips": float(ver_raw["max_holiday_gap_diff_pips"]),
            "min_daily_change_corr": float(min_corr),
        }

    output_cfg = loaded_config["output"]
    stop_unless(check=isinstance(output_cfg, dict), message="output section must be a mapping")
    for key in ("csv_filename", "xlsx_filename", "sheet_name"):
        stop_unless(
            check=isinstance(output_cfg.get(key), str) and bool(output_cfg[key].strip()),
            message=f"output.{key} must be a non-empty string",
        )

    input_hashes: dict[str, str] = {"source_workbook": _file_sha256(path=source_workbook)}
    if reference_clock_csv is not None:
        input_hashes["reference_clock_csv"] = _file_sha256(path=reference_clock_csv)

    validated = {
        "config_path": resolved_config_path,
        "paths": {
            "source_workbook": source_workbook,
            "reference_clock_csv": reference_clock_csv,
            "cleaned_directory": cleaned_directory,
        },
        "source": {
            "sheet_name": sheet_name.strip(),
            "header_row": header_row,
        },
        "series": tuple(series_specs),
        "spread": spread_cfg,
        "verification": verification_cfg,
        "output": {
            "csv_filename": output_cfg["csv_filename"].strip(),
            "xlsx_filename": output_cfg["xlsx_filename"].strip(),
            "sheet_name": output_cfg["sheet_name"].strip(),
        },
        "loaded_config": loaded_config,
    }
    return validated, input_hashes


def align_configured_series(
    *,
    config: dict[str, Any],
) -> tuple[dict[str, dict[date, float]], dict[str, list[dict[str, Any]]], dict[str, int]]:
    workbook_path = config["paths"]["source_workbook"]
    sheet_name = config["source"]["sheet_name"]
    header_row = config["source"]["header_row"]

    workbook = openpyxl.load_workbook(filename=workbook_path, read_only=True, data_only=True)
    try:
        stop_unless(
            check=sheet_name in workbook.sheetnames,
            message=f"sheet {sheet_name!r} not found in {workbook_path}; available: {workbook.sheetnames}",
        )
        rows = list(workbook[sheet_name].iter_rows(values_only=True))
    finally:
        workbook.close()

    stop_unless(check=len(rows) > header_row + 1, message=f"no data rows below header_row={header_row} in {workbook_path}")
    data_rows = rows[header_row + 1 :]

    aligned_by_series: dict[str, dict[date, float]] = {}
    gap_rows_by_series: dict[str, list[dict[str, Any]]] = {}
    skipped_by_series: dict[str, int] = {}

    for spec in config["series"]:
        name = spec["name"]
        d_col = spec["date_column"]
        v_col = spec["value_column"]

        raw_pairs: list[tuple[date, float]] = []
        raw_dates_seen: set[date] = set()
        skipped_non_date = 0

        for row_offset, row in enumerate(data_rows, start=header_row + 2):
            raw_d_cell = row[d_col] if d_col < len(row) else None
            raw_v_cell = row[v_col] if v_col < len(row) else None
            parsed_d = _try_parse_date(value=raw_d_cell)
            if parsed_d is None:
                if raw_d_cell is not None or raw_v_cell is not None:
                    skipped_non_date += 1
                continue

            parsed_v = _parse_optional_positive_float(
                value=raw_v_cell,
                field_name=f"{workbook_path.name}:{name}:row{row_offset}({parsed_d})",
            )
            if parsed_v is None:
                continue

            stop_unless(check=parsed_d not in raw_dates_seen, message=f"duplicate raw date {parsed_d} in series {name}")
            raw_dates_seen.add(parsed_d)
            raw_pairs.append((parsed_d, parsed_v))

        stop_unless(check=len(raw_pairs) >= 1, message=f"no valid observations found for series {name}")
        raw_pairs.sort(key=lambda pair: pair[0])

        aligned_map: dict[date, float] = {}
        gaps: list[dict[str, Any]] = []
        prev_aligned: date | None = None

        for idx, (raw_d, val) in enumerate(raw_pairs):
            true_d = previous_weekday(trade_date=raw_d)
            stop_unless(check=true_d not in aligned_map, message=f"duplicate aligned date {true_d} in series {name}")
            if prev_aligned is not None:
                stop_unless(
                    check=true_d > prev_aligned,
                    message=f"non-increasing aligned date {true_d} after {prev_aligned} in series {name}",
                )
            aligned_map[true_d] = val
            prev_aligned = true_d

            if idx >= 1 and previous_weekday(trade_date=raw_d) != raw_pairs[idx - 1][0]:
                gaps.append(
                    {
                        "bbg_date": raw_d.isoformat(),
                        "prev_raw_date": raw_pairs[idx - 1][0].isoformat(),
                        "aligned_date": true_d.isoformat(),
                        "value": val,
                    }
                )

        aligned_by_series[name] = aligned_map
        gap_rows_by_series[name] = gaps
        skipped_by_series[name] = skipped_non_date

    return aligned_by_series, gap_rows_by_series, skipped_by_series


def verify_against_reference_clock(
    *,
    aligned_by_series: dict[str, dict[date, float]],
    gap_rows_by_series: dict[str, list[dict[str, Any]]],
    config: dict[str, Any],
) -> dict[str, Any] | None:
    ref_path = config["paths"]["reference_clock_csv"]
    if ref_path is None:
        return None

    ver_cfg = config["verification"]
    date_col = ver_cfg["reference_date_column"]
    val_col = ver_cfg["reference_value_column"]
    start_d = ver_cfg["start_date"]
    end_d = ver_cfg["end_date"]

    ref_by_date: dict[date, float] = {}
    with ref_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames or []
        stop_unless(
            check=date_col in fieldnames and val_col in fieldnames,
            message=f"reference CSV {ref_path} must contain columns {date_col!r} and {val_col!r}",
        )
        for row in reader:
            d = _parse_iso_date(value=row[date_col], field_name=f"{ref_path.name}.{date_col}")
            if not (start_d <= d <= end_d):
                continue
            val = _parse_optional_positive_float(value=row[val_col], field_name=f"{ref_path.name}:{d}.{val_col}")
            if val is not None:
                ref_by_date[d] = val

    series_name = ver_cfg["series_name"]
    bbg_map = aligned_by_series[series_name]
    overlap_dates = sorted(set(bbg_map.keys()) & set(ref_by_date.keys()))
    stop_unless(check=len(overlap_dates) >= 2, message=f"insufficient reference overlap: N={len(overlap_dates)}")

    xs = [bbg_map[d] for d in overlap_dates]
    ys = [ref_by_date[d] for d in overlap_dates]
    diffs_pips = [10_000.0 * (x - y) for x, y in zip(xs, ys, strict=True)]
    abs_pips = [abs(e) for e in diffs_pips]

    mae_pips = sum(abs_pips) / len(abs_pips)
    median_abs_pips = statistics.median(abs_pips)
    p95_abs_pips = sorted(abs_pips)[int(0.95 * len(abs_pips))]
    max_abs_pips = max(abs_pips)
    mean_bias_pips = sum(diffs_pips) / len(diffs_pips)

    r_lvl = compute_pearson_correlation(xs=xs, ys=ys)
    dxs = [xs[i] - xs[i - 1] for i in range(1, len(xs))]
    dys = [ys[i] - ys[i - 1] for i in range(1, len(ys))]
    r_chg = compute_pearson_correlation(xs=dxs, ys=dys)

    gap_errors: list[dict[str, Any]] = []
    for gap in gap_rows_by_series[series_name]:
        aligned_d = date.fromisoformat(gap["aligned_date"])
        if aligned_d in ref_by_date:
            diff_p = 10_000.0 * (gap["value"] - ref_by_date[aligned_d])
            gap_errors.append(
                {
                    "bbg_date": gap["bbg_date"],
                    "prev_raw_date": gap["prev_raw_date"],
                    "aligned_date": gap["aligned_date"],
                    "bbg_value": gap["value"],
                    "ref_value": ref_by_date[aligned_d],
                    "diff_pips": round(diff_p, 3),
                }
            )
    max_gap_diff_pips = max((abs(item["diff_pips"]) for item in gap_errors), default=0.0)

    stop_unless(
        check=mae_pips <= ver_cfg["max_mae_pips"],
        message=f"reference verification failed: MAE {mae_pips:.2f}p > {ver_cfg['max_mae_pips']:.2f}p",
    )
    stop_unless(
        check=max_abs_pips <= ver_cfg["max_abs_diff_pips"],
        message=f"reference verification failed: max|diff| {max_abs_pips:.2f}p > {ver_cfg['max_abs_diff_pips']:.2f}p",
    )
    stop_unless(
        check=max_gap_diff_pips <= ver_cfg["max_holiday_gap_diff_pips"],
        message=(
            f"reference verification failed: max holiday-gap |diff| "
            f"{max_gap_diff_pips:.2f}p > {ver_cfg['max_holiday_gap_diff_pips']:.2f}p"
        ),
    )
    stop_unless(
        check=r_chg >= ver_cfg["min_daily_change_corr"],
        message=f"reference verification failed: r_chg {r_chg:.5f} < {ver_cfg['min_daily_change_corr']:.5f}",
    )

    return {
        "series_name": series_name,
        "reference_clock_csv": str(ref_path),
        "window": {"start_date": start_d.isoformat(), "end_date": end_d.isoformat()},
        "overlap_count": len(overlap_dates),
        "mean_bias_pips": round(mean_bias_pips, 4),
        "mae_pips": round(mae_pips, 4),
        "median_abs_pips": round(median_abs_pips, 4),
        "p95_abs_pips": round(p95_abs_pips, 4),
        "max_abs_pips": round(max_abs_pips, 4),
        "level_corr": round(r_lvl, 6),
        "daily_change_corr": round(r_chg, 6),
        "holiday_gap_rows_checked": len(gap_errors),
        "max_holiday_gap_diff_pips": round(max_gap_diff_pips, 4),
        "holiday_gap_details": gap_errors,
    }


def construct_aligned_panel(
    *,
    aligned_by_series: dict[str, dict[date, float]],
    config: dict[str, Any],
) -> list[dict[str, Any]]:
    series_names = [spec["name"] for spec in config["series"]]
    all_dates = sorted({d for name in series_names for d in aligned_by_series[name].keys()})
    stop_unless(check=len(all_dates) >= 1, message="aligned panel has zero dates")

    spread_cfg = config["spread"]
    panel_rows: list[dict[str, Any]] = []
    for d in all_dates:
        row: dict[str, Any] = {"Date": d}
        for name in series_names:
            row[name] = aligned_by_series[name].get(d)
        if spread_cfg is not None:
            c_off = row[spread_cfg["offshore_series"]]
            c_on = row[spread_cfg["onshore_series"]]
            if c_off is not None and c_on is not None:
                ratio = c_off / c_on
                row["cnh_per_cny"] = round(ratio, 6)
                row["cnh_minus_cny"] = round(c_off - c_on, 6)
                row["log_cnh_over_cny"] = round(math.log(ratio), 8)
            else:
                row["cnh_per_cny"] = None
                row["cnh_minus_cny"] = None
                row["log_cnh_over_cny"] = None
        panel_rows.append(row)

    dates = [r["Date"] for r in panel_rows]
    stop_unless(
        check=len(dates) == len(set(dates)) and dates == sorted(dates),
        message="aligned panel dates are not unique and strictly increasing",
    )
    return panel_rows


def _panel_columns(*, config: dict[str, Any]) -> list[str]:
    columns = ["Date"] + [spec["name"] for spec in config["series"]]
    if config["spread"] is not None:
        columns.extend(["cnh_per_cny", "cnh_minus_cny", "log_cnh_over_cny"])
    return columns


def save_alignment_artifacts(
    *,
    panel_rows: list[dict[str, Any]],
    verification: dict[str, Any] | None,
    skipped_by_series: dict[str, int],
    config: dict[str, Any],
    input_hashes: dict[str, str],
) -> dict[str, Any]:
    cleaned_dir = config["paths"]["cleaned_directory"]
    cleaned_dir.mkdir(parents=True, exist_ok=True)
    columns = _panel_columns(config=config)

    csv_path = cleaned_dir / config["output"]["csv_filename"]
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in panel_rows:
            out_row: dict[str, Any] = {}
            for col in columns:
                val = row[col]
                if val is None:
                    out_row[col] = ""
                elif isinstance(val, date) and not isinstance(val, datetime):
                    out_row[col] = val.isoformat()
                else:
                    out_row[col] = val
            writer.writerow(out_row)

    xlsx_path = cleaned_dir / config["output"]["xlsx_filename"]
    workbook = openpyxl.Workbook()
    ws_data = workbook.active
    ws_data.title = config["output"]["sheet_name"]
    ws_data.append(columns)
    for row in panel_rows:
        values = []
        for col in columns:
            val = row[col]
            if isinstance(val, date) and not isinstance(val, datetime):
                values.append(datetime(val.year, val.month, val.day))
            else:
                values.append(val)
        ws_data.append(values)
    for cell in ws_data["A"][1:]:
        cell.number_format = "yyyy-mm-dd"
    ws_data.freeze_panes = "A2"

    ws_meta = workbook.create_sheet(title="Metadata")
    ws_meta.append(["Item", "Value"])
    ws_meta.append(["Alignment Rule", "true_date = PreviousWeekday(BbgDate) (Mon->Fri, Tue->Mon, ..., Fri->Thu)"])
    ws_meta.append(["Timestamp Convention", "Tokyo 17:30 JST = Beijing 16:30 CST = 08:30 UTC (BFIX T173)"])
    ws_meta.append(["Source Workbook", str(config["paths"]["source_workbook"])])
    ws_meta.append(["Missing / Holiday Policy", "No forward-filling across holidays or missing dates"])
    ws_meta.append(["Generated UTC", datetime.now(tz=timezone.utc).isoformat()])
    workbook.save(filename=xlsx_path)

    series_counts = {
        spec["name"]: sum(1 for row in panel_rows if row[spec["name"]] is not None)
        for spec in config["series"]
    }
    both_count = (
        sum(1 for row in panel_rows if row["cnh_per_cny"] is not None)
        if config["spread"] is not None
        else None
    )

    run_record = {
        "timestamp_utc": datetime.now(tz=timezone.utc).isoformat(),
        "config_path": str(config["config_path"]),
        "config": config["loaded_config"],
        "input_sha256": input_hashes,
        "skipped_non_date_rows": skipped_by_series,
        "verification": verification,
        "artifacts": {
            "csv": str(csv_path),
            "xlsx": str(xlsx_path),
        },
        "summary": {
            "total_rows": len(panel_rows),
            "first_date": panel_rows[0]["Date"].isoformat(),
            "last_date": panel_rows[-1]["Date"].isoformat(),
            "non_missing_by_series": series_counts,
            "both_legs_non_missing": both_count,
        },
    }
    record_path = cleaned_dir / "run_record.json"
    with record_path.open("w", encoding="utf-8") as handle:
        json.dump(run_record, handle, indent=2)

    return {
        "panel_rows": panel_rows,
        "verification": verification,
        "run_record": run_record,
    }


def replicate_bloomberg_t173_alignment(
    *,
    config_path: str | Path,
    base_directory: str | Path | None = None,
    cleaned_directory_override: str | Path | None = None,
) -> dict[str, Any]:
    config, input_hashes = validate_alignment_config(
        config_path=config_path,
        base_directory=base_directory,
        cleaned_directory_override=cleaned_directory_override,
    )
    aligned_by_series, gap_rows_by_series, skipped_by_series = align_configured_series(config=config)
    verification = verify_against_reference_clock(
        aligned_by_series=aligned_by_series,
        gap_rows_by_series=gap_rows_by_series,
        config=config,
    )
    panel_rows = construct_aligned_panel(aligned_by_series=aligned_by_series, config=config)
    return save_alignment_artifacts(
        panel_rows=panel_rows,
        verification=verification,
        skipped_by_series=skipped_by_series,
        config=config,
        input_hashes=input_hashes,
    )
