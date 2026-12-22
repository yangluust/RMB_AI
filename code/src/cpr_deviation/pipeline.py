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
