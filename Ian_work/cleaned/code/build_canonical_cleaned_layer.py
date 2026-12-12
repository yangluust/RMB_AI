#!/usr/bin/env python3
"""Promote a documented processed-source snapshot into the cleaned layer.

This is deliberately limited to forecast-observation facts and dimensions.
Researcher-derived Z, volatility, consensus-gap, FE, and regression fields
remain downstream analysis outputs.
"""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys

import numpy as np
import pandas as pd


PROJECT = Path(__file__).resolve().parents[2]
INPUT = PROJECT / "Fixed Effects - institution, quarter and horizon/output/behavior_fe_panel_h252.csv.gz"
OUTPUT = PROJECT / "cleaned/data"
CODE = Path(__file__).resolve()

FACT_COLUMNS = [
    "date", "company", "target_id", "event_panel_date", "forecast_level", "forecast_log",
    "canonical_source_period", "source_periods", "source_period_count", "cross_series_value_conflict",
    "target_event_type", "target_year", "target_quarter", "target_calendar_end", "target_fixing_date",
    "target_fixing_day_index", "pair_first_snapshot_date", "pair_last_snapshot_date",
    "snapshot_on_or_after_target", "forecast_value_outlier_flag", "database_events_on_panel_day",
    "numerical_events_on_panel_day", "same_value_events_on_panel_day", "any_same_day_timing_ambiguous",
    "sample_entry_with_preexisting_forecast", "first_event_calendar_date", "last_event_calendar_date",
    "any_vintage_conflict", "last_database_event_date", "forecast_level_lag1", "forecast_log_lag1",
    "first_report_on_panel_day", "numerical_revision_today", "inaction_today", "revision_level_panel",
    "revision_log_panel", "horizon_fixing_days", "horizon_calendar_days", "risk_set_observed",
    "horizon_month_21d", "horizon_week_5d",
]

HORIZON_JOIN_COLUMNS = ["horizon_month_21d", "horizon_week_5d", "horizon_month_21d_fe_id", "horizon_week_5d_fe_id"]

DATE_COLUMNS = [
    "date", "event_panel_date", "target_calendar_end", "target_fixing_date", "pair_first_snapshot_date",
    "pair_last_snapshot_date", "first_event_calendar_date", "last_event_calendar_date", "last_database_event_date",
]


def digest(path: Path) -> str:
    h = sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def write_csv(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, compression={"method": "gzip", "mtime": 0} if path.suffix == ".gz" else None, date_format="%Y-%m-%d")


def main() -> None:
    input_hash_before = digest(INPUT)
    panel = pd.read_csv(INPUT, compression="gzip", usecols=FACT_COLUMNS + ["horizon_month_21d_fe_id", "horizon_week_5d_fe_id"], low_memory=False)
    for col in DATE_COLUMNS:
        panel[col] = pd.to_datetime(panel[col], errors="coerce")
    key = ["date", "company", "target_id"]
    if panel.duplicated(key).any():
        raise ValueError("Canonical forecast fact key is not unique")
    if panel["forecast_level"].le(0).any() or panel["forecast_log"].isna().any():
        raise ValueError("Forecast levels must be positive and logs must be present")

    institution = panel[["company"]].drop_duplicates().sort_values("company").reset_index(drop=True)
    institution["institution_id"] = np.arange(1, len(institution) + 1, dtype="int64")
    institution = institution[["institution_id", "company"]]

    target_cols = ["target_id", "target_event_type", "target_year", "target_quarter", "target_calendar_end", "target_fixing_date", "target_fixing_day_index"]
    target_raw = panel[target_cols].copy()
    # Annual and Q4 source labels can refer to the same year-end target.  The
    # active panel records target_quarter=4 for the quarterly label and NA for
    # the annual label; retain the canonical value and record this rule below.
    target_raw["target_quarter"] = target_raw.groupby("target_id")["target_quarter"].transform(lambda s: s.fillna(s.dropna().iloc[0]) if s.notna().any() else s)
    target = target_raw.drop_duplicates().sort_values("target_id").reset_index(drop=True)
    if target["target_id"].duplicated().any():
        raise ValueError("Target dimension is not one row per target_id")
    target["target_dimension_id"] = np.arange(1, len(target) + 1, dtype="int64")
    target = target[["target_dimension_id", *target_cols]]

    panel_with_horizon = panel[HORIZON_JOIN_COLUMNS].drop_duplicates().sort_values(HORIZON_JOIN_COLUMNS).reset_index(drop=True)
    panel_with_horizon["horizon_dimension_id"] = np.arange(1, len(panel_with_horizon) + 1, dtype="int64")
    horizon = panel_with_horizon[["horizon_dimension_id", *HORIZON_JOIN_COLUMNS]]

    # Foreign-key checks are performed before writing the fact table.
    if not panel["company"].isin(institution["company"]).all():
        raise AssertionError("Institution foreign key check failed")
    if not panel["target_id"].isin(target["target_id"]).all():
        raise AssertionError("Target foreign key check failed")
    fact = panel[list(dict.fromkeys(FACT_COLUMNS + HORIZON_JOIN_COLUMNS))].copy()
    fact = fact.merge(institution, on="company", how="left", validate="many_to_one")
    fact = fact.merge(target[["target_dimension_id", "target_id"]], on="target_id", how="left", validate="many_to_one")
    fact = fact.merge(horizon, on=HORIZON_JOIN_COLUMNS, how="left", validate="many_to_one")
    if fact[["institution_id", "target_dimension_id", "horizon_dimension_id"]].isna().any().any():
        raise AssertionError("Generated foreign keys contain missing values")
    fact = fact[["institution_id", "target_dimension_id", "horizon_dimension_id", *FACT_COLUMNS]]

    write_csv(fact, OUTPUT / "forecast_observation_fact_h252.csv.gz")
    write_csv(institution, OUTPUT / "institution_dimension.csv")
    write_csv(target, OUTPUT / "target_dimension.csv")
    write_csv(horizon, OUTPUT / "horizon_dimension.csv")

    input_hash_after = digest(INPUT)
    if input_hash_before != input_hash_after:
        raise AssertionError("Input hash changed while building cleaned layer")

    codebook = pd.DataFrame([
        {"table": "forecast_observation_fact_h252", "column": c, "grain": "one observation date × company × target_id", "role": "processed-source fact or cleaned event field", "units_or_format": "documented in cleaned/README.md", "missing_rule": "preserve source missingness; no zero fill"}
        for c in ["institution_id", "target_dimension_id", "horizon_dimension_id", *FACT_COLUMNS]
    ] + [
        {"table": "institution_dimension", "column": c, "grain": "one company", "role": "dimension identifier", "units_or_format": "identifier", "missing_rule": "not missing"}
        for c in institution.columns
    ] + [
        {"table": "target_dimension", "column": c, "grain": "one target_id", "role": "target dimension", "units_or_format": "identifier/date/category", "missing_rule": "preserve source missingness"}
        for c in target.columns
    ] + [
        {"table": "horizon_dimension", "column": c, "grain": "one month-horizon × week-horizon combination", "role": "horizon dimension", "units_or_format": "fixing-day bins", "missing_rule": "not missing"}
        for c in horizon.columns
    ])
    codebook.to_csv(OUTPUT / "codebook.csv", index=False)

    metadata = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "input": {"path": str(INPUT.relative_to(PROJECT)), "sha256": input_hash_before, "role": "processed active FE panel; not upstream raw source"},
        "tables": {
            "forecast_observation_fact_h252": {"path": "cleaned/data/forecast_observation_fact_h252.csv.gz", "rows": int(len(fact)), "columns": int(fact.shape[1]), "primary_key": ["date", "company", "target_id"]},
            "institution_dimension": {"path": "cleaned/data/institution_dimension.csv", "rows": int(len(institution)), "primary_key": ["institution_id"]},
            "target_dimension": {"path": "cleaned/data/target_dimension.csv", "rows": int(len(target)), "primary_key": ["target_dimension_id"], "natural_key": ["target_id"]},
            "horizon_dimension": {"path": "cleaned/data/horizon_dimension.csv", "rows": int(len(horizon)), "primary_key": ["horizon_dimension_id"], "natural_key": HORIZON_JOIN_COLUMNS},
        },
        "foreign_keys": [
            {"fact": "institution_id", "dimension": "institution_dimension.institution_id"},
            {"fact": "target_dimension_id", "dimension": "target_dimension.target_dimension_id"},
            {"fact": "horizon_dimension_id", "dimension": "horizon_dimension.horizon_dimension_id"},
        ],
        "validation": {
            "primary_key_unique": True,
            "institution_foreign_keys_valid": True,
            "target_foreign_keys_valid": True,
            "horizon_foreign_keys_valid": True,
            "input_hash_unchanged": True,
            "no_z_or_volatility_columns_promoted": True,
        },
        "target_label_reconciliation": {
            "rule": "fill target_quarter NA only when the same target_id has one non-missing target_quarter value",
            "reconciled_target_ids": int((panel.groupby("target_id")["target_quarter"].nunique(dropna=True).gt(0) & panel.groupby("target_id")["target_quarter"].apply(lambda s: s.isna().any())).sum()),
        },
        "code_sha256": digest(CODE),
        "python_version": sys.version,
        "platform": platform.platform(),
        "limitations": [
            "This is a processed-source canonical snapshot promoted from the active FE panel.",
            "The upstream intraday CFETS basket construction remains unavailable; this layer does not claim upstream raw-data replication.",
            "Researcher-derived Z, volatility, consensus-gap, and FE analysis variables remain outside this canonical fact layer.",
        ],
    }
    (OUTPUT / "canonical_cleaned_layer_metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metadata, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
