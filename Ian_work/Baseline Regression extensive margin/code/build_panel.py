#!/usr/bin/env python3
"""Build the shared diagnostic parent: cumulative Z, daily Z, Lbin, controls."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
MODULE = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = MODULE / "config/diagnostics.json"

LBIN_LABELS = ["1-10", "11-15", "16-21", "22-42", "43-63", "64-105", "106-147", "148+"]


def main(config_path: Path) -> None:
    cfg = json.loads(config_path.read_text())
    s = cfg["sample"]
    W = int(cfg["rolling_window_fixing_days"])
    edges = [0.0] + [float(x) for x in cfg["lbin_edges"][1:-1]] + [np.inf]
    if len(edges) - 1 != len(LBIN_LABELS):
        raise ValueError("Lbin edge count does not match labels")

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

    fe = pd.read_csv(
        ROOT / cfg["inputs"]["fe_panel"],
        usecols=["date", "company", "target_id", "decision_quarter",
                 "horizon_month_21d", "pre_revision_consensus_gap_log",
                 "px_close_1d_volatility_20d_lag1_fixing_day",
                 "fixing_days_since_previous_forecast_reset"],
    )
    fe["date"] = pd.to_datetime(fe["date"])
    if fe.duplicated(["date", "company", "target_id"]).any():
        raise ValueError("duplicate FE keys")
    fe = fe.rename(columns={"fixing_days_since_previous_forecast_reset": "L"})
    panel = au.merge(fe, on=["date", "company", "target_id"], how="left", validate="one_to_one")
    panel["horizon_bin"] = panel["horizon_month_21d"]
    miss_h = panel["horizon_bin"].isna()
    panel.loc[miss_h, "horizon_bin"] = np.ceil(panel.loc[miss_h, "horizon_fixing_days"] / 21)

    # cumulative exposure
    cum = pd.read_csv(ROOT / cfg["inputs"]["cumulative_fd"],
                      usecols=["date", "company", "target_id", "cumulative_fd_bp"])
    cum["date"] = pd.to_datetime(cum["date"])
    if cum.duplicated(["date", "company", "target_id"]).any():
        raise ValueError("duplicate cumulative keys")
    panel = panel.merge(cum, on=["date", "company", "target_id"], how="left", validate="one_to_one")
    panel["Zcum"] = panel["cumulative_fd_bp"] / 100.0
    panel["Zcumplus"] = panel["Zcum"].clip(lower=0)
    panel["Zcumminus"] = (-panel["Zcum"]).clip(lower=0)

    # calendar: FE fixing dates (same set as daily controls)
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

    # daily exposure: FD at t-1
    cal["fd_lag"] = cal["daily_fd_bp"].shift(1)
    cal["Zdaily"] = cal["fd_lag"] / 100.0
    cal["Zdailyplus"] = cal["Zdaily"].clip(lower=0)
    cal["Zdailyminus"] = (-cal["Zdaily"]).clip(lower=0)

    # 21-day rolling controls ending at t-1
    cal["mkt21"] = cal["market_daily_log_change"].rolling(W, min_periods=W).sum().shift(1)
    cal["bsk21"] = cal["bsk_filled"].rolling(W, min_periods=W).sum().shift(1)
    cal["bsk_missing_days"] = cal["bsk_missing"].rolling(W, min_periods=W).sum().shift(1)
    cal["mkt_missing_days"] = cal["mkt_missing"].rolling(W, min_periods=W).sum().shift(1)
    cal["fd_missing_days"] = cal["fd_missing"].rolling(W, min_periods=W).sum().shift(1)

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

    panel["Lbin"] = pd.cut(panel["L"], bins=edges, labels=LBIN_LABELS, right=True)

    u = panel.drop_duplicates("date")[["date", "px_close_1d_volatility_20d_lag1_fixing_day"]].dropna()
    mu = float(u["px_close_1d_volatility_20d_lag1_fixing_day"].mean())
    sd = float(u["px_close_1d_volatility_20d_lag1_fixing_day"].std(ddof=0))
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
    out = MODULE / cfg["output"]
    out.parent.mkdir(parents=True, exist_ok=True)
    panel.to_csv(out, index=False, compression={'method': 'gzip', 'mtime': 0} if str(out).endswith('.gz') else None)

    c = panel[panel["common_sample"]].copy()
    b = panel[panel["base_sample"]].copy()
    l = panel[panel["base_sample"] & panel["lbin_ok"]].copy()
    z = panel[panel["base_sample"] & panel["lbin_ok"] & panel["zdaily_ok"]].copy()
    lb = c.groupby("Lbin", observed=True).agg(
        rows=("D", "size"), revisions=("D", "sum"), du=("Du", "sum"), dd=("Dd", "sum"),
        revision_days=("date", lambda s: c.loc[s.index, "date"][c.loc[s.index, "D"] == 1].nunique()),
        companies=("company", "nunique"),
    ).reset_index()
    lb["Lbin"] = lb["Lbin"].astype(str)
    coverage = {
        "sample_rows": int(len(panel)),
        "sample_dates": int(panel["date"].nunique()),
        "available": {
            "Zcum": int(panel["Zcum"].notna().sum()),
            "Zdaily": int(panel["Zdaily"].notna().sum()),
            "L": int(panel["Lbin"].notna().sum()),
            "controls": int(panel[["G", "prior_log", "R21", "B21", "vol_z"]].notna().all(axis=1).sum()),
        },
        "base_rows": int(len(b)),
        "base_dates": int(b["date"].nunique()),
        "first_base_date": str(b["date"].min().date()),
        "last_base_date": str(b["date"].max().date()),
        "lbin_rows": int(len(l)),
        "lbin_dates": int(l["date"].nunique()),
        "zdaily_rows": int(len(z)),
        "zdaily_dates": int(z["date"].nunique()),
        "common_rows": int(len(c)),
        "common_dates": int(c["date"].nunique()),
        "common_revisions": int(c["D"].sum()),
        "common_du": int(c["Du"].sum()),
        "common_dd": int(c["Dd"].sum()),
        "first_common_date": str(c["date"].min().date()),
        "last_common_date": str(c["date"].max().date()),
        "basket": {
            "zero_filled_rows": int(c["basket_zero_filled"].sum()),
            "share_zero_filled": float(c["basket_zero_filled"].mean()),
            "missing_days_mean": float(c["bsk_missing_days"].mean()),
            "missing_days_max": int(c["bsk_missing_days"].max()),
        },
        "lbin": lb.to_dict(orient="records"),
        "fe_levels": {
            "company": int(c["company"].nunique()),
            "quarter": int(c["decision_quarter"].nunique()),
            "horizon_bin": int(c["horizon_bin"].nunique()),
        },
        "volatility_standardization": {"mean": mu, "sd": sd, "unique_dates": int(len(u))},
        "distributions": {
            "Zcum": {k: float(v) for k, v in c["Zcum"].describe(percentiles=[.05, .5, .95]).items()},
            "Zdaily": {k: float(v) for k, v in c["Zdaily"].describe(percentiles=[.05, .5, .95]).items()},
        },
    }
    (MODULE / "output/coverage.json").write_text(json.dumps(coverage, indent=1))
    codebook = {
        "grain": "institution x target x fixing day",
        "key": ["date", "company", "target_id"],
        "base_sample": "Zcum and controls available; old-baseline window and prior rule",
        "common_sample": "base sample with Lbin and daily Z available (intersection)",
        "outcomes": {"Y": "10000*(log current - log audited prior), bp",
                     "D": "1 if Y != 0", "Du": "1 if Y > 0", "Dd": "1 if Y < 0"},
        "exposures": {
            "Zcum": "sum of daily_fd_bp over (reset,t-1], /100",
            "Zdaily": "daily_fd_bp at t-1, /100",
        },
        "L": "fixing days since previous forecast reset",
        "Lbin": LBIN_LABELS,
        "controls": {
            "G": "pre_revision_consensus_gap_log * 100; split G+/G-",
            "R21/B21": "21-day rolling market/basket log change ending t-1, *100; split",
            "prior_log": "log audited prior forecast",
            "vol_z": "lagged 20-day volatility, standardized on unique sample dates",
        },
        "basket_missing_rule": cfg["basket_missing_rule"],
    }
    (MODULE / "output/codebook.json").write_text(json.dumps(codebook, indent=1))
    print(json.dumps(coverage, indent=1))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    args = parser.parse_args()
    main(args.config)
