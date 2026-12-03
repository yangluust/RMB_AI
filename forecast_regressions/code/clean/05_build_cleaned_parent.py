#!/usr/bin/env python3
"""Cleaned M2 parent at c=0.4221. Same formula as build_cleaned_parent.py."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import CLEAN, RAW  # noqa: E402

C = 0.4221


def main() -> None:
    if not (0 <= C < 1):
        raise ValueError("c outside [0,1)")
    parent = pd.read_csv(CLEAN / "parent_diagnostics.csv.gz", parse_dates=["date"], low_memory=False)
    report = pd.read_csv(RAW / "report_availability.csv.gz", parse_dates=["date"], low_memory=False)
    daily = pd.read_csv(RAW / "daily_availability.csv.gz", parse_dates=["date"], low_memory=False)

    report["cleaned_report_level"] = (report["raw_report_level"] - C * report["reference_consensus"]) / (1.0 - C)
    report.loc[report["reference_consensus"].isna(), "cleaned_report_level"] = np.nan
    daily = daily.merge(
        report[["report_id", "raw_report_level", "cleaned_report_level"]],
        on="report_id", how="left", validate="many_to_one",
    )
    daily = daily.sort_values(["company", "target_id", "date"]).reset_index(drop=True)
    daily["cleaned_prior_level"] = daily.groupby(["company", "target_id"], sort=False)["cleaned_report_level"].shift(1)
    daily["raw_prior_level"] = daily.groupby(["company", "target_id"], sort=False)["raw_report_level"].shift(1)
    use = [
        "date", "company", "target_id", "report_id", "cleaned_report_level", "cleaned_prior_level",
        "raw_report_level", "raw_prior_level",
    ]
    panel = parent.merge(daily[use], on=["date", "company", "target_id"], how="left", validate="one_to_one")
    panel["cleaned_forecast_level"] = panel["cleaned_report_level"]
    panel["cleaned_prior_log"] = np.log(panel["cleaned_prior_level"])
    panel["cleaned_revision_bp"] = 10000.0 * (
        np.log(panel["cleaned_forecast_level"]) - np.log(panel["cleaned_prior_level"])
    )
    panel["raw_revision_check_bp"] = 10000.0 * (
        np.log(panel["raw_report_level"]) - np.log(panel["raw_prior_level"])
    )
    panel["cleaned_available"] = panel["cleaned_forecast_level"].notna() & panel["cleaned_prior_level"].notna()
    panel["Du_clean"] = np.where(panel["cleaned_available"], (panel["cleaned_revision_bp"] > 0).astype(float), np.nan)
    panel["Dd_clean"] = np.where(panel["cleaned_available"], (panel["cleaned_revision_bp"] < 0).astype(float), np.nan)
    panel["direction_changed"] = np.where(
        panel["cleaned_available"] & panel["D"].eq(1),
        (np.sign(panel["cleaned_revision_bp"]) != np.sign(panel["Y"])).astype(float),
        0.0,
    )
    base = panel["base_sample"].astype(bool)
    d1 = base & panel["D"].eq(1)
    available = d1 & panel["cleaned_available"]
    audit = {
        "m2_base_rows": int(base.sum()),
        "cleaned_available_base": int((base & panel["cleaned_available"]).sum()),
        "cleaned_up": int(panel.loc[available, "Du_clean"].sum()),
        "cleaned_down": int(panel.loc[available, "Dd_clean"].sum()),
        "direction_changed": int(panel.loc[available, "direction_changed"].sum()),
        "raw_up": int(panel.loc[available, "Du"].sum()),
        "raw_down": int(panel.loc[available, "Dd"].sum()),
    }
    expected = {
        "cleaned_available_base": 231446,
        "cleaned_up": 1746,
        "cleaned_down": 2640,
        "direction_changed": 260,
        "raw_up": 1676,
        "raw_down": 2710,
    }
    for name, value in expected.items():
        if audit[name] != value:
            raise ValueError(f"{name} is {audit[name]}, recorded {value}")
    out = CLEAN / "cleaned_m2_parent.csv.gz"
    panel.to_csv(out, index=False, compression={"method": "gzip", "mtime": 0}, date_format="%Y-%m-%d")
    (CLEAN / "cleaned_parent_audit.json").write_text(json.dumps(audit, indent=1))
    print(json.dumps(audit, indent=1))


if __name__ == "__main__":
    main()
