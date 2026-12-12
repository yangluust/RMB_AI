#!/usr/bin/env python3
"""Build the constant-c cleaned M2 parent from frozen report-state tables.

Formula: b = (f - c F) / (1 - c), c = 0.4221 (pooled c).
The cleaned prior control is the held cleaned level on the previous fixing day.
Only report states are converted; inaction is held, so D=0 rows must have
cleaned revision exactly zero.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
MODULE = Path(__file__).resolve().parents[1]
CFG = json.loads((MODULE / "config/cleaned_m2.json").read_text())
OUT = MODULE / "output"
OUT.mkdir(parents=True, exist_ok=True)


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1, allow_nan=False) + "\n")


def main() -> None:
    c = float(CFG["c"])
    if not (0 <= c < 1):
        raise ValueError("c outside [0,1)")

    m2 = pd.read_csv(ROOT / CFG["m2_parent"], parse_dates=["date"], low_memory=False)
    report = pd.read_csv(MODULE / CFG["report_availability"], parse_dates=["date"], low_memory=False)
    daily = pd.read_csv(MODULE / CFG["daily_availability"], parse_dates=["date"], low_memory=False)

    report["cleaned_report_level"] = (
        report["raw_report_level"] - c * report["reference_consensus"]
    ) / (1.0 - c)
    report.loc[report["reference_consensus"].isna(), "cleaned_report_level"] = np.nan

    daily = daily.merge(
        report[["report_id", "raw_report_level", "cleaned_report_level"]],
        on="report_id",
        how="left",
        validate="many_to_one",
    )
    daily = daily.sort_values(["company", "target_id", "date"]).reset_index(drop=True)
    daily["cleaned_prior_level"] = daily.groupby(["company", "target_id"], sort=False)[
        "cleaned_report_level"
    ].shift(1)
    daily["raw_prior_level"] = daily.groupby(["company", "target_id"], sort=False)[
        "raw_report_level"
    ].shift(1)
    daily["prior_date"] = daily.groupby(["company", "target_id"], sort=False)["date"].shift(1)

    use = [
        "date",
        "company",
        "target_id",
        "report_id",
        "cleaned_report_level",
        "cleaned_prior_level",
        "raw_report_level",
        "raw_prior_level",
        "prior_date",
    ]
    panel = m2.merge(
        daily[use], on=["date", "company", "target_id"], how="left", validate="one_to_one"
    )

    panel["cleaned_forecast_level"] = panel["cleaned_report_level"]
    panel["cleaned_prior_level"] = panel["cleaned_prior_level"]
    panel["cleaned_prior_log"] = np.log(panel["cleaned_prior_level"])
    panel["cleaned_revision_bp"] = 10000.0 * (
        np.log(panel["cleaned_forecast_level"]) - np.log(panel["cleaned_prior_level"])
    )
    panel["absY"] = panel["Y"].abs()
    panel["abs_cleaned_revision_bp"] = panel["cleaned_revision_bp"].abs()
    panel["raw_revision_check_bp"] = 10000.0 * (
        np.log(panel["raw_report_level"]) - np.log(panel["raw_prior_level"])
    )
    panel["cleaned_available"] = (
        panel["cleaned_forecast_level"].notna() & panel["cleaned_prior_level"].notna()
    )
    panel["D_clean"] = np.where(
        panel["cleaned_available"], (panel["cleaned_revision_bp"].abs() > 1e-8).astype(float), np.nan
    )
    panel["Du_clean"] = np.where(
        panel["cleaned_available"], (panel["cleaned_revision_bp"] > 0).astype(float), np.nan
    )
    panel["Dd_clean"] = np.where(
        panel["cleaned_available"], (panel["cleaned_revision_bp"] < 0).astype(float), np.nan
    )
    panel["direction_changed"] = np.where(
        panel["cleaned_available"] & panel["D"].eq(1),
        (np.sign(panel["cleaned_revision_bp"]) != np.sign(panel["Y"])).astype(float),
        0.0,
    )
    panel["cleaned_zero"] = (
        panel["cleaned_available"] & panel["D"].eq(1) & (panel["cleaned_revision_bp"].abs() <= 1e-8)
    )

    base = panel["base_sample"].astype(bool)
    d1 = base & panel["D"].eq(1)
    d0 = base & panel["D"].eq(0)
    raw_check = panel.loc[d1 & panel["raw_revision_check_bp"].notna()]
    raw_diff = (raw_check["Y"] - raw_check["raw_revision_check_bp"]).abs()

    coverage = {
        "c": c,
        "formula": CFG["cleaning"]["formula"],
        "m2_rows": int(len(panel)),
        "m2_base_rows": int(base.sum()),
        "m2_d1_rows": int(d1.sum()),
        "cleaned_available_base": int((base & panel["cleaned_available"]).sum()),
        "cleaned_available_d1": int((d1 & panel["cleaned_available"]).sum()),
        "cleaned_missing_base": int((base & ~panel["cleaned_available"]).sum()),
        "d0_artificial_cleaned_revision": int((d0 & (panel["cleaned_revision_bp"].abs() > 1e-8)).sum()),
        "direction_changed": int(panel.loc[d1 & panel["cleaned_available"], "direction_changed"].sum()),
        "cleaned_zero_d1": int(panel.loc[d1 & panel["cleaned_available"], "cleaned_zero"].sum()),
        "raw_du_dd": {
            "du": int(panel.loc[d1, "Du"].sum()),
            "dd": int(panel.loc[d1, "Dd"].sum()),
        },
        "cleaned_du_dd": {
            "du": int(panel.loc[d1 & panel["cleaned_available"], "Du_clean"].sum()),
            "dd": int(panel.loc[d1 & panel["cleaned_available"], "Dd_clean"].sum()),
        },
        "raw_revision_check": {
            "n": int(len(raw_check)),
            "max_abs_diff_bp": float(raw_diff.max()) if len(raw_diff) else None,
            "n_gt_1e-8": int((raw_diff > 1e-8).sum()),
        },
        "input_sha256": {
            "report_availability.csv.gz": sha(MODULE / CFG["report_availability"]),
            "daily_availability.csv.gz": sha(MODULE / CFG["daily_availability"]),
            "m2_parent": sha(ROOT / CFG["m2_parent"]),
        },
    }

    out = MODULE / CFG["output"]
    panel.to_csv(out, index=False, compression={"method": "gzip", "mtime": 0})
    write_json(OUT / "coverage.json", coverage)
    write_json(
        OUT / "codebook.json",
        {
            "table": "cleaned_m2_parent",
            "grain": "institution x target x fixing day",
            "n_rows": int(len(panel)),
            "columns": {col: str(dtype) for col, dtype in panel.dtypes.items()},
            "definitions": {
                "cleaned_forecast_level": "b = (f - cF)/(1-c), held at the current report state",
                "cleaned_prior_level": "held cleaned level on the previous fixing day",
                "cleaned_prior_log": "log(cleaned_prior_level)",
                "cleaned_revision_bp": "10000*(log b_t - log b_{t-1})",
                "D_clean": "1{cleaned revision nonzero}; defined only when both endpoints available",
                "Du_clean": "1{cleaned revision > 0}; 0 for D=0",
                "Dd_clean": "1{cleaned revision < 0}; 0 for D=0",
                "direction_changed": "1{sign(cleaned revision) != sign(raw revision)} for D=1",
                "cleaned_zero": "1{cleaned revision == 0} for D=1",
            },
        },
    )
    print(json.dumps(coverage, indent=1))


if __name__ == "__main__":
    main()
