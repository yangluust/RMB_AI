#!/usr/bin/env python3
"""Build the 21-fixing-day rolling baseline parent."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
MODULE = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = MODULE / "config/parent.json"


def main(config_path: Path) -> None:
    cfg = json.loads(config_path.read_text())
    s = cfg["sample"]
    W = int(cfg["rolling_window_fixing_days"])

    au = pd.read_csv(
        ROOT / cfg["inputs"]["audited_panel"],
        usecols=["date", "company", "target_id", "forecast_level",
                 "forecast_level_prior_audited", "revision_level_audited",
                 "revision_event_audited", "horizon_fixing_days"],
    )
    au["date"] = pd.to_datetime(au["date"])
    au = au[(au["date"] >= s["start"]) & (au["date"] <= s["end"])].copy()
    au = au[au["horizon_fixing_days"] <= s["max_horizon_fixing_days"]]
    au = au[au["forecast_level"].notna() & au["forecast_level_prior_audited"].notna()].copy()
    au = au[(au["forecast_level"] > 0) & (au["forecast_level_prior_audited"] > 0)].copy()
    au["Y"] = 10000.0 * (np.log(au["forecast_level"]) - np.log(au["forecast_level_prior_audited"]))
    au["D"] = (au["Y"].abs() > 1e-12).astype(int)
    au["Du"] = (au["Y"] > 0).astype(int)
    au["Dd"] = (au["Y"] < 0).astype(int)
    event_mismatch = int((au["D"] != au["revision_event_audited"].astype(int)).sum())

    fe = pd.read_csv(
        ROOT / cfg["inputs"]["fe_panel"],
        usecols=["date", "company", "target_id", "decision_quarter",
                 "horizon_month_21d", "pre_revision_consensus_gap_log",
                 "px_close_1d_volatility_20d_lag1_fixing_day"],
    )
    fe["date"] = pd.to_datetime(fe["date"])
    if fe.duplicated(["date", "company", "target_id"]).any():
        raise ValueError("duplicate FE keys")
    panel = au.merge(fe, on=["date", "company", "target_id"], how="left", validate="one_to_one")
    panel["horizon_bin"] = panel["horizon_month_21d"]
    missing_hb = panel["horizon_bin"].isna()
    panel.loc[missing_hb, "horizon_bin"] = np.ceil(panel.loc[missing_hb, "horizon_fixing_days"] / 21)

    # canonical fixing calendar from the FE panel (same as daily controls)
    cal = fe[["date"]].drop_duplicates().sort_values("date").reset_index(drop=True)
    fd = pd.read_csv(ROOT / cfg["inputs"]["daily_fd"], usecols=["fixing_date", "daily_fd_bp"])
    fd["date"] = pd.to_datetime(fd["fixing_date"])
    fd = fd[["date", "daily_fd_bp"]].drop_duplicates("date")
    cal = cal.merge(fd, on="date", how="left")
    dc = pd.read_csv(ROOT / cfg["inputs"]["daily_controls"],
                     usecols=["date", "market_daily_log_change", "basket_log_change"])
    dc["date"] = pd.to_datetime(dc["date"])
    cal = cal.merge(dc, on="date", how="left").sort_values("date").reset_index(drop=True)

    cal["fd_missing"] = cal["daily_fd_bp"].isna()
    cal["mkt_missing"] = cal["market_daily_log_change"].isna()
    cal["bsk_missing"] = cal["basket_log_change"].isna()
    cal["bsk_filled"] = cal["basket_log_change"].fillna(0.0)

    cal["fd21"] = cal["daily_fd_bp"].rolling(W, min_periods=W).sum().shift(1)
    cal["mkt21"] = cal["market_daily_log_change"].rolling(W, min_periods=W).sum().shift(1)
    cal["bsk21"] = cal["bsk_filled"].rolling(W, min_periods=W).sum().shift(1)
    cal["bsk_missing_days"] = cal["bsk_missing"].rolling(W, min_periods=W).sum().shift(1)
    cal["mkt_missing_days"] = cal["mkt_missing"].rolling(W, min_periods=W).sum().shift(1)
    cal["fd_missing_days"] = cal["fd_missing"].rolling(W, min_periods=W).sum().shift(1)

    panel = panel.merge(
        cal[["date", "fd21", "mkt21", "bsk21", "bsk_missing_days",
             "mkt_missing_days", "fd_missing_days"]],
        on="date", how="left",
    )

    panel["Z21"] = panel["fd21"] / 100.0
    panel["Zplus"] = panel["Z21"].clip(lower=0)
    panel["Zminus"] = (-panel["Z21"]).clip(lower=0)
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

    # volatility standardization: unique dates in the sample, before complete-case
    u = panel.drop_duplicates("date")[["date", "px_close_1d_volatility_20d_lag1_fixing_day"]].dropna()
    mu = float(u["px_close_1d_volatility_20d_lag1_fixing_day"].mean())
    sd = float(u["px_close_1d_volatility_20d_lag1_fixing_day"].std(ddof=0))
    panel["vol_z"] = (panel["px_close_1d_volatility_20d_lag1_fixing_day"] - mu) / sd

    panel["fd_window_complete"] = panel["fd21"].notna() & (panel["fd_missing_days"] == 0)
    panel["market_window_complete"] = panel["mkt21"].notna() & (panel["mkt_missing_days"] == 0)
    panel["basket_zero_filled"] = panel["bsk_missing_days"] > 0
    panel["complete_controls"] = (
        panel["fd_window_complete"] & panel["market_window_complete"]
        & panel["bsk21"].notna() & panel["G"].notna() & panel["vol_z"].notna()
        & panel["prior_log"].notna()
    )

    keep = [
        "date", "company", "target_id", "decision_quarter", "horizon_bin",
        "horizon_fixing_days", "forecast_level", "forecast_level_prior_audited",
        "Y", "D", "Du", "Dd", "prior_log",
        "Z21", "Zplus", "Zminus", "G", "Gplus", "Gminus",
        "R21", "Rplus", "Rminus", "B21", "Bplus", "Bminus", "vol_z",
        "fd_window_complete", "market_window_complete", "basket_zero_filled",
        "bsk_missing_days", "mkt_missing_days", "fd_missing_days",
        "complete_controls",
    ]
    panel = panel[keep].sort_values(["date", "company", "target_id"]).reset_index(drop=True)
    out = MODULE / cfg["output"]
    out.parent.mkdir(parents=True, exist_ok=True)
    panel.to_csv(out, index=False)

    c = panel[panel["complete_controls"]].copy()
    coverage = {
        "sample_rows": int(len(panel)),
        "sample_dates": int(panel["date"].nunique()),
        "revisions_sample": int(panel["D"].sum()),
        "revisions_complete": int(c["D"].sum()),
        "complete_rows": int(len(c)),
        "complete_dates": int(c["date"].nunique()),
        "first_complete_date": str(c["date"].min().date()),
        "last_complete_date": str(c["date"].max().date()),
        "missing_rows": {
            "Z21": int(panel["Z21"].isna().sum()),
            "G": int(panel["G"].isna().sum()),
            "vol": int(panel["vol_z"].isna().sum()),
            "prior": int(panel["prior_log"].isna().sum()),
            "fd_window": int((~panel["fd_window_complete"]).sum()),
            "market_window": int((~panel["market_window_complete"]).sum()),
        },
        "basket": {
            "zero_filled_rows": int(panel["basket_zero_filled"].sum()),
            "share_zero_filled": float(panel["basket_zero_filled"].mean()),
            "missing_days_mean": float(panel["bsk_missing_days"].mean()),
            "missing_days_max": int(panel["bsk_missing_days"].max()),
            "distribution": {str(int(k)): int(v) for k, v in panel["bsk_missing_days"].value_counts().sort_index().items()},
        },
        "outcomes_complete": {
            "D": int(c["D"].sum()), "Du": int(c["Du"].sum()), "Dd": int(c["Dd"].sum()),
            "D_equals_Du_plus_Dd": bool((c["D"] == c["Du"] + c["Dd"]).all()),
        },
        "fe_levels": {
            "company": int(c["company"].nunique()),
            "quarter": int(c["decision_quarter"].nunique()),
            "horizon_bin": int(c["horizon_bin"].nunique()),
        },
        "year_counts": {str(int(k)): int(v) for k, v in c.groupby(c["date"].dt.year).size().items()},
        "revision_event_mismatch": event_mismatch,
        "volatility_standardization": {"mean": mu, "sd": sd, "unique_dates": int(len(u))},
    }
    (MODULE / "output/coverage.json").write_text(json.dumps(coverage, indent=1))
    codebook = {
        "grain": "institution x target x fixing day",
        "key": ["date", "company", "target_id"],
        "outcomes": {
            "Y": "10000*(log current - log audited prior), bp",
            "D": "1 if Y != 0", "Du": "1 if Y > 0", "Dd": "1 if Y < 0",
        },
        "exposure": {
            "Z21": "sum of daily_fd_bp over 21 fixing days ending t-1, /100 (100bp units)",
            "Zplus/Zminus": "positive/negative part of Z21",
        },
        "controls": {
            "G": "pre_revision_consensus_gap_log * 100 (100bp units)",
            "Gplus/Gminus": "positive/negative part of G",
            "R21/B21": "21-day rolling market/basket log change ending t-1, *100 (100bp units)",
            "Rplus/Rminus/Bplus/Bminus": "positive/negative parts",
            "prior_log": "log audited prior forecast",
            "vol_z": "lagged 20-day volatility, standardized on unique sample dates",
        },
        "basket_missing_rule": "missing daily basket log change contributes zero before rolling",
        "sample": s,
        "rolling_window_fixing_days": W,
    }
    (MODULE / "output/codebook.json").write_text(json.dumps(codebook, indent=1))
    print(json.dumps(coverage, indent=1))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    args = parser.parse_args()
    main(args.config)
