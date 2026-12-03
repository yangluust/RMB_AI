#!/usr/bin/env python3
"""Build the h<=252 behavior panel from the packaged event panel.

Same rules as Fixed Effects - institution, quarter and horizon/code/build_behavior_fe_panel.py.
Output stays in forecast_regressions/cleaned_data.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import CLEAN, RAW  # noqa: E402

CONFIG = json.loads((RAW / "config" / "behavior_fe.json").read_text(encoding="utf-8"))
INPUT_PANEL = RAW / "daily_fixing_event_panel_exposure_20bp.csv.gz"
OUTPUT_PANEL = CLEAN / "behavior_fe_panel_h252.csv.gz"


def add_time_fe(panel: pd.DataFrame) -> pd.DataFrame:
    source = str(CONFIG["time_fe"]["source_column"])
    panel[source] = pd.to_datetime(panel[source], errors="raise")
    if panel[source].isna().any():
        raise ValueError("Time FE source date contains missing values")
    panel["decision_year"] = panel[source].dt.year.astype("int16")
    panel["decision_quarter"] = panel[source].dt.to_period("Q").astype(str)
    if panel["decision_quarter"].isna().any():
        raise ValueError("Failed to construct decision quarter")
    return panel


def add_fe_ids(panel: pd.DataFrame) -> pd.DataFrame:
    panel["horizon_fixing_days"] = pd.to_numeric(panel["horizon_fixing_days"], errors="raise")
    if panel["horizon_fixing_days"].isna().any() or (panel["horizon_fixing_days"] <= 0).any():
        raise ValueError("Analysis panel contains missing or non-positive horizon values")
    if not np.allclose(panel["horizon_fixing_days"], np.round(panel["horizon_fixing_days"])):
        raise ValueError("horizon_fixing_days must be integer fixing-day counts")
    main_name = str(CONFIG["horizon_fe"]["main"]["output_column"])
    main_days = int(CONFIG["horizon_fe"]["main"]["fixing_days_per_bin"])
    robustness_name = str(CONFIG["horizon_fe"]["robustness"]["output_column"])
    robustness_days = int(CONFIG["horizon_fe"]["robustness"]["fixing_days_per_bin"])
    panel[main_name] = np.ceil(panel["horizon_fixing_days"] / main_days).astype("int16")
    panel[robustness_name] = np.ceil(panel["horizon_fixing_days"] / robustness_days).astype("int16")
    level_columns = {
        "institution": ("company", "institution_fe_id"),
        "time": ("decision_quarter", "time_fe_quarter_id"),
        "horizon_main": (main_name, "horizon_month_21d_fe_id"),
        "horizon_robustness": (robustness_name, "horizon_week_5d_fe_id"),
    }
    for _level_name, (column, id_column) in level_columns.items():
        if panel[column].isna().any():
            raise ValueError(f"FE column contains missing values: {column}")
        values = sorted(panel[column].astype(str).unique())
        mapping = {value: index for index, value in enumerate(values)}
        panel[id_column] = panel[column].astype(str).map(mapping).astype("int32")
    return panel


def main() -> None:
    panel = pd.read_csv(INPUT_PANEL, compression="gzip", low_memory=False)
    required = ["date", "company", "target_id", "horizon_fixing_days", "numerical_revision_today", "risk_set_observed"]
    missing = sorted(set(required) - set(panel.columns))
    if missing:
        raise ValueError(f"Input panel missing required columns: {missing}")
    input_rows = len(panel)
    panel["risk_set_observed"] = panel["risk_set_observed"].astype(bool)
    panel["numerical_revision_today"] = panel["numerical_revision_today"].astype(bool)
    panel["revision_event"] = panel["numerical_revision_today"].astype("int8")
    panel["date"] = pd.to_datetime(panel["date"], errors="raise")
    panel["horizon_fixing_days"] = pd.to_numeric(panel["horizon_fixing_days"], errors="coerce")
    max_horizon = int(CONFIG["sample"]["max_horizon_fixing_days"])
    keep = panel["horizon_fixing_days"].le(max_horizon)
    if bool(CONFIG["sample"]["require_risk_set_observed"]):
        keep &= panel["risk_set_observed"]
    panel = panel.loc[keep].copy()
    if panel.empty:
        raise ValueError("Analysis sample is empty after sample restrictions")
    key = ["date", "company", "target_id"]
    if panel.duplicated(key).any():
        raise ValueError(f"Input panel key is not unique: {key}")
    panel = add_time_fe(panel)
    panel = add_fe_ids(panel)
    if len(panel) != 314633:
        raise ValueError(f"FE row count {len(panel)} != 314633")
    if panel["date"].min() != pd.Timestamp("2016-01-04") or panel["date"].max() != pd.Timestamp("2022-02-28"):
        raise ValueError("FE date range does not match the recorded panel")
    if int(panel["revision_event"].sum()) != 5983:
        raise ValueError(f"revision events {int(panel['revision_event'].sum())} != 5983")
    OUTPUT_PANEL.parent.mkdir(parents=True, exist_ok=True)
    panel.to_csv(OUTPUT_PANEL, index=False, compression="gzip", date_format="%Y-%m-%d")
    print(json.dumps({
        "input_rows": input_rows,
        "rows": int(len(panel)),
        "revision_event_rows": int(panel["revision_event"].sum()),
        "date_min": panel["date"].min().date().isoformat(),
        "date_max": panel["date"].max().date().isoformat(),
        "output": str(OUTPUT_PANEL),
    }, indent=1))


if __name__ == "__main__":
    main()
