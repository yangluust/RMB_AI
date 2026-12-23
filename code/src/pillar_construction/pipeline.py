from datetime import date, datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import warnings

import numpy as np
import openpyxl
import yaml

XT_COLUMNS = ("Date", "Xt")
ALIGNED_COLUMNS = ("Date", "Xt830", "Xt1730", "S_CP", "close")
PILLAR_COLUMNS = (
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
DATE_FORMATS = ("%d %b %Y", "%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d")


class CheckFailed(Exception):
    def __init__(self, *, message):
        self.message = message
        super().__init__(message)


def stop_unless(*, check, message):
    if not check:
        raise CheckFailed(message=message)


def _try_parse_date(*, value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        text = value.strip()
        for fmt in DATE_FORMATS:
            try:
                return datetime.strptime(text, fmt).date()
            except ValueError:
                continue
    return None


def _parse_iso_date(*, value, field_name):
    parsed = _try_parse_date(value=value)
    stop_unless(check=parsed is not None, message=f"{field_name} is not a valid date: {value}")
    return parsed


def _to_optional_float(*, value, field_name):
    if value is None:
        return None
    if isinstance(value, bool):
        raise CheckFailed(message=f"{field_name} cannot be boolean")
    if isinstance(value, str) and not value.strip():
        return None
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


def _load_sheet_rows(*, path, sheet_name=None):
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Workbook contains no default style")
        workbook = openpyxl.load_workbook(filename=path, read_only=False, data_only=True)
    try:
        if sheet_name is not None:
            stop_unless(
                check=sheet_name in workbook.sheetnames,
                message=f"sheet '{sheet_name}' not found in {path}",
            )
            sheet = workbook[sheet_name]
        else:
            sheet = workbook.active
        return list(sheet.iter_rows(values_only=True))
    finally:
        workbook.close()


def read_fx_quote_table(*, path, expected_currency_count, years):
    rows = _load_sheet_rows(path=path)
    stop_unless(check=len(rows) >= 2, message=f"FX quote workbook is empty: {path}")
    header = rows[0]
    stop_unless(
        check=len(header) == 1 + expected_currency_count and str(header[0]).strip() == "Date",
        message=f"FX quote workbook {path} must have Date + {expected_currency_count} currency columns",
    )

    year_set = set(years)
    quotes_by_date = {}
    for row_idx, raw_row in enumerate(rows[1:], start=2):
        if all(cell is None for cell in raw_row):
            continue
        row_date = _parse_iso_date(value=raw_row[0], field_name=f"{path.name}:row{row_idx}.Date")
        if row_date.year not in year_set:
            continue
        stop_unless(
            check=row_date not in quotes_by_date,
            message=f"duplicate date {row_date} in {path}",
        )
        quote_values = []
        for col_idx in range(1, 1 + expected_currency_count):
            val = _to_optional_float(
                value=raw_row[col_idx],
                field_name=f"{path.name}:row{row_idx}.col{col_idx}",
            )
            if val is not None:
                stop_unless(
                    check=val > 0.0,
                    message=f"non-positive FX quote on {row_date} col {col_idx} in {path}: {val}",
                )
            quote_values.append(val)
        quotes_by_date[row_date] = tuple(quote_values)

    stop_unless(check=len(quotes_by_date) > 0, message=f"no data rows in {path}")
    return quotes_by_date


def _read_weights(*, workbook_paths, sheet_names, weight_sources, years, currency_count):
    loaded_sheets = {}
    for key in ("weights_1720", "weights_2124"):
        rows = _load_sheet_rows(path=workbook_paths[key], sheet_name=sheet_names[key])
        data_rows = [row for row in rows[1:] if row and row[0] is not None]
        stop_unless(
            check=len(data_rows) == currency_count,
            message=f"{key} sheet '{sheet_names[key]}' has {len(data_rows)} rows, expected {currency_count}",
        )
        loaded_sheets[key] = data_rows

    weights_by_year = {}
    for year in years:
        stop_unless(check=year in weight_sources, message=f"missing weight_sources entry for year {year}")
        src = weight_sources[year]
        wb_key = src["workbook"]
        col_idx = int(src["column_index"])
        stop_unless(check=wb_key in loaded_sheets, message=f"unknown weight workbook key: {wb_key}")
        values = []
        for r_idx, row in enumerate(loaded_sheets[wb_key], start=1):
            stop_unless(check=col_idx < len(row), message=f"column_index {col_idx} out of range in {wb_key}")
            val = _to_optional_float(value=row[col_idx], field_name=f"{wb_key}[{year}].row{r_idx}")
            stop_unless(
                check=val is not None and val > 0.0,
                message=f"weight for year {year} row {r_idx} must be strictly positive",
            )
            values.append(val)
        weights_by_year[year] = tuple(values)
    return weights_by_year


def _read_s_cp_directory(*, directory):
    files = sorted(Path(directory).glob("*.xlsx"))
    stop_unless(check=len(files) > 0, message=f"no .xlsx files found in {directory}")
    s_cp_by_date = {}
    file_hashes = {}
    for file_path in files:
        file_hashes[file_path.name] = _file_sha256(path=file_path)
        rows = _load_sheet_rows(path=file_path)
        for row in rows[1:]:
            if not row or len(row) < 2 or row[0] is None:
                continue
            parsed_date = _try_parse_date(value=row[0])
            if parsed_date is None:
                continue
            val = _to_optional_float(value=row[1], field_name=f"{file_path.name}:{parsed_date}.S_CP")
            if val is not None:
                stop_unless(
                    check=val > 0.0,
                    message=f"non-positive S_CP on {parsed_date} in {file_path.name}: {val}",
                )
                s_cp_by_date[parsed_date] = val
    stop_unless(check=len(s_cp_by_date) > 0, message=f"no valid S_CP observations in {directory}")
    return s_cp_by_date, file_hashes


def _read_close_workbook(*, path, sheet_name, value_column):
    rows = _load_sheet_rows(path=path, sheet_name=sheet_name)
    stop_unless(check=len(rows) >= 2, message=f"close workbook is empty: {path}")
    header = [str(col).strip() if col is not None else "" for col in rows[0]]
    stop_unless(
        check="Date" in header and value_column in header,
        message=f"close workbook {path} [{sheet_name}] must contain 'Date' and {value_column!r} columns",
    )
    date_idx = header.index("Date")
    close_idx = header.index(value_column)
    close_by_date = {}
    for row in rows[1:]:
        if not row or row[date_idx] is None:
            continue
        parsed_date = _try_parse_date(value=row[date_idx])
        if parsed_date is None:
            continue
        val = _to_optional_float(value=row[close_idx], field_name=f"{path.name}:{parsed_date}.{value_column}")
        if val is not None:
            stop_unless(
                check=val > 0.0,
                message=f"non-positive {value_column} on {parsed_date} in {path}: {val}",
            )
            close_by_date[parsed_date] = val
    stop_unless(check=len(close_by_date) > 0, message=f"no valid close observations in {path}")
    return close_by_date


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


def validate_inputs_and_config(
    *,
    config_path,
    base_directory=None,
    cleaned_directory_override=None,
):
    resolved_config_path = Path(config_path).resolve()
    stop_unless(check=resolved_config_path.exists(), message=f"missing config file: {resolved_config_path}")
    with resolved_config_path.open("r", encoding="utf-8") as handle:
        loaded_config = yaml.safe_load(handle)
    stop_unless(check=isinstance(loaded_config, dict), message="config must be a YAML mapping")

    for section in ("paths", "sheets", "columns", "basket", "holiday_moves", "validation"):
        stop_unless(check=section in loaded_config, message=f"config missing required section: {section}")

    root_dir = (
        Path(base_directory).resolve()
        if base_directory is not None
        else resolved_config_path.parent.parent
    )

    paths_cfg = loaded_config["paths"]
    required_path_keys = (
        "fx_830_workbook",
        "fx_1730_workbook",
        "weights_1720_workbook",
        "weights_2124_workbook",
        "s_cp_directory",
        "close_workbook",
        "cleaned_directory",
    )
    resolved_paths = {}
    for key in required_path_keys:
        stop_unless(
            check=isinstance(paths_cfg.get(key), str) and bool(paths_cfg[key].strip()),
            message=f"paths.{key} must be a non-empty string",
        )
        resolved_paths[key] = _resolve_path(base_directory=root_dir, raw_path=paths_cfg[key])

    if cleaned_directory_override is not None:
        resolved_paths["cleaned_directory"] = Path(cleaned_directory_override).resolve()

    for key in required_path_keys[:-1]:
        stop_unless(check=resolved_paths[key].exists(), message=f"missing raw input for {key}: {resolved_paths[key]}")

    basket_cfg = loaded_config["basket"]
    currency_count = basket_cfg.get("currency_count")
    stop_unless(
        check=isinstance(currency_count, int) and not isinstance(currency_count, bool) and currency_count > 0,
        message="basket.currency_count must be a positive integer",
    )

    years = basket_cfg.get("years")
    stop_unless(
        check=isinstance(years, list) and len(years) > 0 and all(isinstance(y, int) for y in years),
        message="basket.years must be a non-empty list of integers",
    )
    stop_unless(check=years == sorted(set(years)), message="basket.years must be strictly increasing and unique")

    w_usd_raw = basket_cfg.get("w_usd")
    stop_unless(check=isinstance(w_usd_raw, dict), message="basket.w_usd must be a mapping")
    w_usd = {}
    for year in years:
        val = w_usd_raw.get(year, w_usd_raw.get(str(year)))
        stop_unless(
            check=isinstance(val, (int, float)) and not isinstance(val, bool) and 0.0 < float(val) < 1.0,
            message=f"basket.w_usd[{year}] must satisfy 0 < w_usd < 1",
        )
        w_usd[year] = float(val)

    anchors_raw = basket_cfg.get("rescale_anchors", {})
    stop_unless(check=isinstance(anchors_raw, dict), message="basket.rescale_anchors must be a mapping")
    rescale_anchors = {}
    for key, val in anchors_raw.items():
        year = int(key)
        stop_unless(check=year in years, message=f"rescale anchor year {year} not in basket.years")
        anchor_date = _parse_iso_date(value=val, field_name=f"rescale_anchors[{year}]")
        stop_unless(
            check=anchor_date.year == year - 1,
            message=f"rescale anchor for {year} must fall in year {year - 1}, got {anchor_date}",
        )
        rescale_anchors[year] = anchor_date

    weight_sources_raw = basket_cfg.get("weight_sources")
    stop_unless(check=isinstance(weight_sources_raw, dict), message="basket.weight_sources must be a mapping")
    weight_sources = {int(k): v for k, v in weight_sources_raw.items()}

    moves_raw = loaded_config["holiday_moves"]
    stop_unless(check=isinstance(moves_raw, list), message="holiday_moves must be a list")
    holiday_moves = []
    for idx, entry in enumerate(moves_raw, start=1):
        stop_unless(check=isinstance(entry, dict), message=f"holiday_moves[{idx}] must be a mapping")
        src_d = _parse_iso_date(value=entry.get("source_date"), field_name=f"holiday_moves[{idx}].source_date")
        tgt_d = _parse_iso_date(value=entry.get("target_date"), field_name=f"holiday_moves[{idx}].target_date")
        stop_unless(check=src_d != tgt_d, message=f"holiday_moves[{idx}] source_date equals target_date ({src_d})")
        holiday_moves.append((src_d, tgt_d))

    tolerance = loaded_config["validation"].get("identity_tolerance")
    stop_unless(
        check=isinstance(tolerance, (int, float)) and not isinstance(tolerance, bool) and float(tolerance) > 0.0,
        message="validation.identity_tolerance must be positive",
    )

    sheets_cfg = loaded_config["sheets"]
    fx_830 = read_fx_quote_table(
        path=resolved_paths["fx_830_workbook"],
        expected_currency_count=currency_count,
        years=years,
    )
    fx_1730 = read_fx_quote_table(
        path=resolved_paths["fx_1730_workbook"],
        expected_currency_count=currency_count,
        years=years,
    )
    weights_by_year = _read_weights(
        workbook_paths={
            "weights_1720": resolved_paths["weights_1720_workbook"],
            "weights_2124": resolved_paths["weights_2124_workbook"],
        },
        sheet_names={
            "weights_1720": sheets_cfg["weights_1720"],
            "weights_2124": sheets_cfg["weights_2124"],
        },
        weight_sources=weight_sources,
        years=years,
        currency_count=currency_count,
    )
    columns_cfg = loaded_config["columns"]
    stop_unless(check=isinstance(columns_cfg, dict), message="columns section must be a mapping")
    close_column = columns_cfg.get("close")
    stop_unless(
        check=isinstance(close_column, str) and bool(close_column.strip()),
        message="columns.close must be a non-empty string",
    )
    s_cp_by_date, s_cp_hashes = _read_s_cp_directory(directory=resolved_paths["s_cp_directory"])
    close_by_date = _read_close_workbook(
        path=resolved_paths["close_workbook"],
        sheet_name=sheets_cfg["close"],
        value_column=close_column.strip(),
    )

    input_hashes = {
        "fx_830_workbook": _file_sha256(path=resolved_paths["fx_830_workbook"]),
        "fx_1730_workbook": _file_sha256(path=resolved_paths["fx_1730_workbook"]),
        "weights_1720_workbook": _file_sha256(path=resolved_paths["weights_1720_workbook"]),
        "weights_2124_workbook": _file_sha256(path=resolved_paths["weights_2124_workbook"]),
        "close_workbook": _file_sha256(path=resolved_paths["close_workbook"]),
        "s_cp_files": s_cp_hashes,
    }

    validated = {
        "config_path": resolved_config_path,
        "paths": resolved_paths,
        "currency_count": currency_count,
        "years": tuple(years),
        "rescale_anchors": rescale_anchors,
        "w_usd": w_usd,
        "holiday_moves": tuple(holiday_moves),
        "identity_tolerance": float(tolerance),
        "loaded_config": loaded_config,
    }
    return validated, fx_830, fx_1730, weights_by_year, s_cp_by_date, close_by_date, input_hashes


def _weighted_geometric_product(*, quotes, weights):
    return float(np.prod([q ** w for q, w in zip(quotes, weights, strict=True)]))


def compute_rescaled_basket_index(*, fx_quotes, weights_by_year, rescale_anchors, years, tolerance):
    rescaled = {}
    multipliers = {}
    sorted_dates = sorted(fx_quotes.keys())

    for year in years:
        weights = weights_by_year[year]
        if year in rescale_anchors:
            anchor = rescale_anchors[year]
            stop_unless(
                check=anchor in fx_quotes and all(v is not None for v in fx_quotes[anchor]),
                message=f"missing FX quotes on rescale anchor date {anchor} for year {year}",
            )
            old_val = rescaled.get(anchor)
            stop_unless(
                check=old_val is not None and old_val > 0.0,
                message=f"missing prior rescaled Xt on anchor date {anchor} for year {year}",
            )
            reweighted = _weighted_geometric_product(quotes=fx_quotes[anchor], weights=weights)
            multiplier = old_val / reweighted
            stop_unless(
                check=abs(multiplier * reweighted - old_val) <= tolerance,
                message=f"rescaling continuity check failed for year {year} at {anchor}",
            )
        else:
            multiplier = 1.0

        multipliers[year] = multiplier
        for d in sorted_dates:
            if d.year != year:
                continue
            row_quotes = fx_quotes[d]
            if any(v is None for v in row_quotes):
                rescaled[d] = None
            else:
                rescaled[d] = multiplier * _weighted_geometric_product(quotes=row_quotes, weights=weights)

    return rescaled, multipliers


def build_rescaled_basket_indices(*, fx_830, fx_1730, weights_by_year, rescale_anchors, years, tolerance):
    xt_830, mult_830 = compute_rescaled_basket_index(
        fx_quotes=fx_830,
        weights_by_year=weights_by_year,
        rescale_anchors=rescale_anchors,
        years=years,
        tolerance=tolerance,
    )
    xt_1730, mult_1730 = compute_rescaled_basket_index(
        fx_quotes=fx_1730,
        weights_by_year=weights_by_year,
        rescale_anchors=rescale_anchors,
        years=years,
        tolerance=tolerance,
    )
    return xt_830, xt_1730, mult_830, mult_1730


def merge_and_align_market_series(*, xt_830, xt_1730, s_cp_by_date, close_by_date, holiday_moves):
    union_dates = sorted(set(xt_830.keys()) | set(xt_1730.keys()))
    merged = {
        d: {
            "Date": d,
            "Xt830": xt_830.get(d),
            "Xt1730": xt_1730.get(d),
            "S_CP": s_cp_by_date.get(d),
        }
        for d in union_dates
    }

    for source_date, target_date in holiday_moves:
        if source_date in merged:
            stop_unless(
                check=target_date in merged,
                message=f"holiday move target date {target_date} missing for source {source_date}",
            )
            merged[target_date]["Xt1730"] = merged[source_date]["Xt1730"]
            del merged[source_date]

    aligned_rows = []
    for d in sorted(merged.keys()):
        row = merged[d]
        close_val = close_by_date.get(d)
        if row["S_CP"] is not None and close_val is not None:
            aligned_rows.append(
                {
                    "Date": d,
                    "Xt830": row["Xt830"],
                    "Xt1730": row["Xt1730"],
                    "S_CP": row["S_CP"],
                    "close": close_val,
                }
            )

    stop_unless(check=len(aligned_rows) >= 2, message="aligned series must contain at least 2 rows")
    for idx in range(1, len(aligned_rows)):
        stop_unless(
            check=aligned_rows[idx - 1]["Date"] < aligned_rows[idx]["Date"],
            message=f"aligned dates are not strictly increasing at {aligned_rows[idx]['Date']}",
        )
    return aligned_rows


def construct_pillars(*, aligned_rows, w_usd, tolerance):
    total = len(aligned_rows)
    pillar_rows = []

    for n in range(total):
        row = aligned_rows[n]
        d = row["Date"]
        xt830 = row["Xt830"]
        xt1730 = row["Xt1730"]
        s_cp = row["S_CP"]

        if n < total - 1:
            exponent = 1.0 - w_usd[d.year]
            xt830_next = aligned_rows[n + 1]["Xt830"]
            if xt830 is not None and xt1730 is not None:
                day_change = (xt1730 / xt830) ** exponent
            else:
                day_change = None
            if xt830_next is not None and xt1730 is not None:
                night_change = (xt830_next / xt1730) ** exponent
            else:
                night_change = None
        else:
            day_change = None
            night_change = None

        st_dt = s_cp * day_change if day_change is not None else None
        st_nt = s_cp * night_change if night_change is not None else None
        sbar = (st_dt * st_nt) / s_cp if (st_dt is not None and st_nt is not None) else None

        if sbar is not None:
            expected_sbar = s_cp * day_change * night_change
            stop_unless(
                check=abs(sbar - expected_sbar) <= tolerance,
                message=f"combined pillar identity failed on {d}",
            )

        pillar_rows.append(
            {
                "Date": d,
                "Xt830": xt830,
                "Xt1730": xt1730,
                "S_CP": s_cp,
                "close": row["close"],
                "day_change": day_change,
                "night_change": night_change,
                "StDT": st_dt,
                "St+1NT": st_nt,
                "Sbart+1": sbar,
            }
        )

    return pillar_rows


def save_pillar_artifacts(
    *,
    xt_830,
    xt_1730,
    aligned_rows,
    pillar_rows,
    mult_830,
    mult_1730,
    validated_config,
    input_hashes,
):
    cleaned_dir = validated_config["paths"]["cleaned_directory"]

    xt_830_rows = [{"Date": d, "Xt": xt_830[d]} for d in sorted(xt_830.keys())]
    xt_1730_rows = [{"Date": d, "Xt": xt_1730[d]} for d in sorted(xt_1730.keys())]

    xt_830_path = cleaned_dir / "xt_830_rescaled.xlsx"
    xt_1730_path = cleaned_dir / "xt_1730_rescaled.xlsx"
    aligned_path = cleaned_dir / "xt_aligned_cleaned.xlsx"
    pillar_path = cleaned_dir / "new_pillar1724.xlsx"

    write_workbook(rows=xt_830_rows, columns=XT_COLUMNS, path=xt_830_path)
    write_workbook(rows=xt_1730_rows, columns=XT_COLUMNS, path=xt_1730_path)
    write_workbook(rows=aligned_rows, columns=ALIGNED_COLUMNS, path=aligned_path)
    write_workbook(rows=pillar_rows, columns=PILLAR_COLUMNS, path=pillar_path)

    complete_pillar_count = sum(
        1 for row in pillar_rows if all(row[col] is not None for col in PILLAR_COLUMNS)
    )
    run_record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "config_path": str(validated_config["config_path"]),
        "config": validated_config["loaded_config"],
        "input_sha256": input_hashes,
        "rescaling_multipliers": {
            "Xt830": {str(y): mult_830[y] for y in validated_config["years"]},
            "Xt1730": {str(y): mult_1730[y] for y in validated_config["years"]},
        },
        "artifacts": {
            "xt_830_rescaled": str(xt_830_path),
            "xt_1730_rescaled": str(xt_1730_path),
            "xt_aligned_cleaned": str(aligned_path),
            "new_pillar1724": str(pillar_path),
        },
        "summary": {
            "xt_830_rows": len(xt_830_rows),
            "xt_1730_rows": len(xt_1730_rows),
            "aligned_rows": len(aligned_rows),
            "pillar_rows": len(pillar_rows),
            "complete_pillar_rows": complete_pillar_count,
            "first_date": pillar_rows[0]["Date"].isoformat(),
            "last_date": pillar_rows[-1]["Date"].isoformat(),
        },
    }

    cleaned_dir.mkdir(parents=True, exist_ok=True)
    with (cleaned_dir / "run_record.json").open("w", encoding="utf-8") as handle:
        json.dump(run_record, handle, indent=2)
        handle.write("\n")

    return {
        "xt_830": xt_830,
        "xt_1730": xt_1730,
        "aligned_rows": aligned_rows,
        "pillar_rows": pillar_rows,
        "run_record": run_record,
    }


def replicate_pillar_construction(
    *,
    config_path,
    base_directory=None,
    cleaned_directory_override=None,
):
    (
        validated_config,
        fx_830,
        fx_1730,
        weights_by_year,
        s_cp_by_date,
        close_by_date,
        input_hashes,
    ) = validate_inputs_and_config(
        config_path=config_path,
        base_directory=base_directory,
        cleaned_directory_override=cleaned_directory_override,
    )
    xt_830, xt_1730, mult_830, mult_1730 = build_rescaled_basket_indices(
        fx_830=fx_830,
        fx_1730=fx_1730,
        weights_by_year=weights_by_year,
        rescale_anchors=validated_config["rescale_anchors"],
        years=validated_config["years"],
        tolerance=validated_config["identity_tolerance"],
    )
    aligned_rows = merge_and_align_market_series(
        xt_830=xt_830,
        xt_1730=xt_1730,
        s_cp_by_date=s_cp_by_date,
        close_by_date=close_by_date,
        holiday_moves=validated_config["holiday_moves"],
    )
    pillar_rows = construct_pillars(
        aligned_rows=aligned_rows,
        w_usd=validated_config["w_usd"],
        tolerance=validated_config["identity_tolerance"],
    )
    return save_pillar_artifacts(
        xt_830=xt_830,
        xt_1730=xt_1730,
        aligned_rows=aligned_rows,
        pillar_rows=pillar_rows,
        mult_830=mult_830,
        mult_1730=mult_1730,
        validated_config=validated_config,
        input_hashes=input_hashes,
    )
