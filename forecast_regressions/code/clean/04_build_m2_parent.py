#!/usr/bin/env python3
"""M2 extensive parent. Same construction as Baseline Regression extensive margin/code/build_panel.py."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import CLEAN, RAW  # noqa: E402

LBIN_LABELS = ["1-10", "11-15", "16-21", "22-42", "43-63", "64-105", "106-147", "148+"]
SAMPLE = {"start": "2017-01-04", "end": "2021-12-31", "max_horizon_fixing_days": 252}
WINDOW = 21
EDGES = [0.0, 10, 15, 21, 42, 63, 105, 147, np.inf]


def main() -> None:
    audited = pd.read_csv(
        CLEAN / "audited_distribution_panel.csv.gz",
        usecols=[
            "date", "company", "target_id", "forecast_level", "forecast_level_prior_audited",
            "revision_level_audited", "revision_event_audited", "horizon_fixing_days",
        ],
    )
    audited["date"] = pd.to_datetime(audited["date"])
    start, end = SAMPLE["start"], SAMPLE["end"]
    audited = audited[(audited["date"] >= start) & (audited["date"] <= end)].copy()
    audited = audited[audited["horizon_fixing_days"] <= SAMPLE["max_horizon_fixing_days"]]
    audited = audited[audited["forecast_level"].notna() & audited["forecast_level_prior_audited"].notna()].copy()
    audited = audited[(audited["forecast_level"] > 0) & (audited["forecast_level_prior_audited"] > 0)].copy()
    audited["Y"] = 10000.0 * (np.log(audited["forecast_level"]) - np.log(audited["forecast_level_prior_audited"]))
    audited["D"] = (audited["Y"].abs() > 1e-12).astype(int)
    audited["Du"] = (audited["Y"] > 0).astype(int)
    audited["Dd"] = (audited["Y"] < 0).astype(int)

    fe = pd.read_csv(
        CLEAN / "behavior_fe_panel_h252.csv.gz",
        usecols=[
            "date", "company", "target_id", "decision_quarter", "horizon_month_21d",
            "pre_revision_consensus_gap_log", "px_close_1d_volatility_20d_lag1_fixing_day",
            "fixing_days_since_previous_forecast_reset",
        ],
    )
    fe["date"] = pd.to_datetime(fe["date"])
    if fe.duplicated(["date", "company", "target_id"]).any():
        raise ValueError("duplicate FE keys")
    fe = fe.rename(columns={"fixing_days_since_previous_forecast_reset": "L"})
    panel = audited.merge(fe, on=["date", "company", "target_id"], how="left", validate="one_to_one")
    panel["horizon_bin"] = panel["horizon_month_21d"]
    miss_h = panel["horizon_bin"].isna()
    panel.loc[miss_h, "horizon_bin"] = np.ceil(panel.loc[miss_h, "horizon_fixing_days"] / 21)

    cumulative = pd.read_csv(CLEAN / "cumulative_fd_panel.csv.gz", usecols=["date", "company", "target_id", "cumulative_fd_bp"])
    cumulative["date"] = pd.to_datetime(cumulative["date"])
    if cumulative.duplicated(["date", "company", "target_id"]).any():
        raise ValueError("duplicate cumulative keys")
    panel = panel.merge(cumulative, on=["date", "company", "target_id"], how="left", validate="one_to_one")
    panel["Zcum"] = panel["cumulative_fd_bp"] / 100.0
    panel["Zcumplus"] = panel["Zcum"].clip(lower=0)
    panel["Zcumminus"] = (-panel["Zcum"]).clip(lower=0)

    cal = fe[["date"]].drop_duplicates().sort_values("date").reset_index(drop=True)
    fd = pd.read_csv(RAW / "daily_fd_primary.csv", usecols=["fixing_date", "daily_fd_bp"])
    fd["date"] = pd.to_datetime(fd["fixing_date"])
    fd = fd[["date", "daily_fd_bp"]].drop_duplicates("date")
    cal = cal.merge(fd, on="date", how="left")
    controls = pd.read_csv(RAW / "daily_controls.csv", usecols=["date", "market_daily_log_change", "basket_log_change"])
    controls["date"] = pd.to_datetime(controls["date"])
    cal = cal.merge(controls, on="date", how="left").sort_values("date").reset_index(drop=True)
    cal["fd_missing"] = cal["daily_fd_bp"].isna()
    cal["mkt_missing"] = cal["market_daily_log_change"].isna()
    cal["bsk_missing"] = cal["basket_log_change"].isna()
    cal["bsk_filled"] = cal["basket_log_change"].fillna(0.0)
    cal["fd_lag"] = cal["daily_fd_bp"].shift(1)
    cal["Zdaily"] = cal["fd_lag"] / 100.0
    cal["Zdailyplus"] = cal["Zdaily"].clip(lower=0)
    cal["Zdailyminus"] = (-cal["Zdaily"]).clip(lower=0)
    cal["mkt21"] = cal["market_daily_log_change"].rolling(WINDOW, min_periods=WINDOW).sum().shift(1)
    cal["bsk21"] = cal["bsk_filled"].rolling(WINDOW, min_periods=WINDOW).sum().shift(1)
    cal["bsk_missing_days"] = cal["bsk_missing"].rolling(WINDOW, min_periods=WINDOW).sum().shift(1)
    cal["mkt_missing_days"] = cal["mkt_missing"].rolling(WINDOW, min_periods=WINDOW).sum().shift(1)
    cal["fd_missing_days"] = cal["fd_missing"].rolling(WINDOW, min_periods=WINDOW).sum().shift(1)
    panel = panel.merge(
        cal[["date", "Zdaily", "Zdailyplus", "Zdailyminus", "mkt21", "bsk21",
             "bsk_missing_days", "mkt_missing_days", "fd_missing_days"]],
        on="date", how="left",
    )
    panel["R21"] = panel["mkt21"] * 100.0
    panel["Rplus"] = panel["R21"].clip(lower=0)
    panel["Rminus"] = (-panel["R21"]).clip(lower=0)
    panel["B21"] = panel["bsk21"] * 100.0
    panel["Bplus"] = panel["B21"].clip(lower=0)
    panel["Bminus"] = (-panel["B21"]).clip(lower=0)
    panel["G"] = panel["pre_revision_consensus_gap_log"] * 100.0
    panel["Gplus"] = panel["G"].clip(lower=0)
    panel["Gminus"] = (-panel["G"]).clip(lower=0)
    panel["prior_log"] = np.log(panel["forecast_level_prior_audited"])
    panel["Lbin"] = pd.cut(panel["L"], bins=EDGES, labels=LBIN_LABELS, right=True)

    unique_vol = panel.drop_duplicates("date")[["date", "px_close_1d_volatility_20d_lag1_fixing_day"]].dropna()
    mu = float(unique_vol["px_close_1d_volatility_20d_lag1_fixing_day"].mean())
    sd = float(unique_vol["px_close_1d_volatility_20d_lag1_fixing_day"].std(ddof=0))
    panel["vol_z"] = (panel["px_close_1d_volatility_20d_lag1_fixing_day"] - mu) / sd
    panel["basket_zero_filled"] = panel["bsk_missing_days"] > 0
    panel["base_sample"] = (
        panel["Zcum"].notna() & panel["G"].notna() & panel["prior_log"].notna()
        & panel["vol_z"].notna() & panel["R21"].notna() & panel["B21"].notna()
    )
    panel["lbin_ok"] = panel["Lbin"].notna()
    panel["zdaily_ok"] = panel["Zdaily"].notna()
    panel["common_sample"] = panel["base_sample"] & panel["lbin_ok"] & panel["zdaily_ok"]

    keep = [
        "date", "company", "target_id", "decision_quarter", "horizon_bin",
        "horizon_fixing_days", "Y", "D", "Du", "Dd", "prior_log",
        "Zcum", "Zcumplus", "Zcumminus", "Zdaily", "Zdailyplus", "Zdailyminus",
        "L", "Lbin", "G", "Gplus", "Gminus",
        "R21", "Rplus", "Rminus", "B21", "Bplus", "Bminus", "vol_z",
        "basket_zero_filled", "bsk_missing_days", "mkt_missing_days", "fd_missing_days",
        "base_sample", "lbin_ok", "zdaily_ok", "common_sample",
    ]
    panel = panel[keep].sort_values(["date", "company", "target_id"]).reset_index(drop=True)
    out = CLEAN / "parent_diagnostics.csv.gz"
    panel.to_csv(out, index=False, compression={"method": "gzip", "mtime": 0}, date_format="%Y-%m-%d")

    common = panel[panel["common_sample"]]
    base = panel[panel["base_sample"]]
    lbin = panel[panel["base_sample"] & panel["lbin_ok"]]
    described = common["Zcum"].describe(percentiles=[0.05, 0.5, 0.95])
    recorded = {
        "count": 232165.0,
        "mean": -0.33026753052690294,
        "std": 0.9391381181052691,
        "min": -7.7096885020110975,
        "5%": -1.7501187879839692,
        "50%": -0.045098203435234296,
        "95%": 0.4388883868016169,
        "max": 1.2548576581884117,
    }
    zcum = {
        "count": float(described["count"]),
        "mean": float(described["mean"]),
        "std": float(described["std"]),
        "min": float(described["min"]),
        "5%": float(described["5%"]),
        "50%": float(described["50%"]),
        "95%": float(described["95%"]),
        "max": float(described["max"]),
    }
    audit = {
        "sample_rows": int(len(panel)),
        "base_rows": int(len(base)),
        "base_dates": int(base["date"].nunique()),
        "lbin_rows": int(len(lbin)),
        "common_rows": int(len(common)),
        "vol_mean": mu,
        "vol_sd": sd,
        "zcum": zcum,
    }
    if audit["sample_rows"] != 252618 or audit["base_rows"] != 232178 or audit["lbin_rows"] != 232178:
        raise ValueError(f"sample counts do not match coverage.json: {audit}")
    if audit["base_dates"] != 1216 or audit["common_rows"] != 232165:
        raise ValueError(f"date or common-sample count mismatch: {audit}")
    if not np.isclose(mu, 0.0024135818769849505, rtol=0, atol=1e-12):
        raise ValueError(f"volatility mean {mu}")
    if not np.isclose(sd, 0.0008420281158091086, rtol=0, atol=1e-12):
        raise ValueError(f"volatility sd {sd}")
    for name, value in recorded.items():
        if not np.isclose(zcum[name], value, rtol=0, atol=1e-8):
            raise ValueError(f"Zcum {name} is {zcum[name]}, recorded {value}")
    (CLEAN / "parent_audit.json").write_text(json.dumps(audit, indent=1))
    print(json.dumps(audit, indent=1))


if __name__ == "__main__":
    main()
