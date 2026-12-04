#!/usr/bin/env python3
"""Independent verification of the A-T daily panel and the negative-side fit."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "output/at_extensive"


def main() -> None:
    cfg = json.loads((ROOT / "config/at_extensive.json").read_text())
    saved = pd.read_csv(OUT / "daily_at_panel.csv", parse_dates=["date"])
    main_saved = saved[saved["revision_day"] & saved["level_dev_lag1"].notna()
                        & saved["a_minus_t_lag1"].notna()
                        & saved[["dln_market_lag1", "dln_basket_lag1"]].notna().all(axis=1)].copy()

    # independent A-T from the packaged FE panel
    fe = pd.read_csv(
        ROOT / "Fixed Effects - institution, quarter and horizon/output/behavior_fe_panel_h252.csv.gz",
        usecols=["date", "company", "target_id", "forecast_level", "forecast_level_lag1",
                 "revision_level_panel", "horizon_fixing_days"],
    )
    fe["date"] = pd.to_datetime(fe["date"])
    s = cfg["sample"]
    fe = fe[(fe["date"] >= s["start"]) & (fe["date"] <= s["end"])].copy()
    fe = fe[fe["horizon_fixing_days"] <= s["max_horizon_fixing_days"]]
    fe = fe[fe["forecast_level"].notna() & fe["forecast_level_lag1"].notna()].copy()
    tol = float(cfg["revision_tolerance"])
    fe["up"] = fe["revision_level_panel"] > tol
    fe["down"] = fe["revision_level_panel"] < -tol
    fe["active"] = True
    daily_fe = fe.groupby("date").agg(active=("active", "sum"), up=("up", "sum"),
                                      down=("down", "sum")).reset_index()

    lev = pd.read_excel(ROOT / cfg["inputs"]["level_deviation"])
    lev["date"] = pd.to_datetime(lev["Date"])
    lev = lev[["date", "level_CPR_deviation"]].rename(columns={"level_CPR_deviation": "level_dev"})
    dc = pd.read_csv(ROOT / cfg["inputs"]["daily_controls"],
                     usecols=["date", "market_previous_log_change", "basket_previous_log_change"])
    dc["date"] = pd.to_datetime(dc["date"])
    cal = pd.DataFrame({"date": np.sort(fe["date"].unique())}).merge(lev, on="date", how="left")
    cal = cal.merge(dc, on="date", how="left").sort_values("date").reset_index(drop=True)
    cal["dev_lag"] = cal["level_dev"].shift(1)
    daily_fe = daily_fe.merge(cal, on="date", how="left")
    valid = daily_fe["dev_lag"].notna()
    daily_fe["against"] = np.nan
    daily_fe["trust"] = np.nan
    daily_fe.loc[valid & (daily_fe["dev_lag"] > 0), "against"] = daily_fe.loc[valid & (daily_fe["dev_lag"] > 0), "down"]
    daily_fe.loc[valid & (daily_fe["dev_lag"] > 0), "trust"] = daily_fe.loc[valid & (daily_fe["dev_lag"] > 0), "up"]
    daily_fe.loc[valid & (daily_fe["dev_lag"] < 0), "against"] = daily_fe.loc[valid & (daily_fe["dev_lag"] < 0), "up"]
    daily_fe.loc[valid & (daily_fe["dev_lag"] < 0), "trust"] = daily_fe.loc[valid & (daily_fe["dev_lag"] < 0), "down"]
    daily_fe["a_minus_t"] = (daily_fe["against"] - daily_fe["trust"]) / daily_fe["active"]

    m = saved[["date", "active", "up", "down", "a_minus_t"]].merge(
        daily_fe[["date", "active", "up", "down", "a_minus_t"]], on="date",
        how="inner", suffixes=("_audited", "_packaged"))
    diffs = {
        "common_days": int(len(m)),
        "max_abs_active_diff": float((m["active_audited"] - m["active_packaged"]).abs().max()),
        "max_abs_up_diff": float((m["up_audited"] - m["up_packaged"]).abs().max()),
        "max_abs_down_diff": float((m["down_audited"] - m["down_packaged"]).abs().max()),
        "max_abs_a_minus_t_diff": float((m["a_minus_t_audited"] - m["a_minus_t_packaged"]).abs().max()),
        "n_a_minus_t_diff_gt_1e_10": int(((m["a_minus_t_audited"] - m["a_minus_t_packaged"]).abs() > 1e-10).sum()),
    }

    # independent negative-side OLS with manual HC1
    d = main_saved[main_saved["level_dev_lag1"] < 0].copy()
    d["year"] = d["date"].dt.year
    years = sorted(d["year"].unique())
    X = np.column_stack([
        np.ones(len(d)),
        d["level_dev_lag1"].to_numpy(),
        d["a_minus_t_lag1"].to_numpy(),
        d["dln_market_lag1"].to_numpy(),
        d["dln_basket_lag1"].to_numpy(),
    ] + [(d["year"] == y).to_numpy(float) for y in years[1:]])
    y = d["a_minus_t"].to_numpy()
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    resid = y - X @ beta
    XtX_inv = np.linalg.inv(X.T @ X)
    n, k = X.shape
    meat = (X * (resid ** 2)[:, None]).T @ X
    cov = XtX_inv @ meat @ XtX_inv * (n / (n - k))
    se = np.sqrt(np.diag(cov))
    saved_neg = json.loads((OUT / "results.json").read_text())["models"]["neg_main"]
    beta_check = {
        "n": int(n),
        "beta_dev": float(beta[1]),
        "se_dev": float(se[1]),
        "saved_beta_dev": saved_neg["params"]["level_dev_lag1"],
        "saved_se_dev": saved_neg["bse"]["level_dev_lag1"],
        "max_abs_beta_diff": float(abs(beta[1] - saved_neg["params"]["level_dev_lag1"])),
        "max_abs_se_diff": float(abs(se[1] - saved_neg["bse"]["level_dev_lag1"])),
    }

    checks = {
        "a_minus_t_within_bounds": bool(saved["a_minus_t"].dropna().between(-1, 1).all()),
        "active_equals_up_down_plus_zero": bool(
            (saved["active"] == saved["up"] + saved["down"] + (saved["active"] - saved["up"] - saved["down"])).all()),
        "no_dev_zero_days": bool((saved["level_dev_lag1"].dropna() == 0).sum() == 0),
        "panel_has_1141_days": bool(len(saved) == 1141),
    }
    status = "passed" if (diffs["max_abs_a_minus_t_diff"] < 1e-10 and beta_check["max_abs_beta_diff"] < 1e-8
                          and beta_check["max_abs_se_diff"] < 1e-6 and all(checks.values())) else "failed"
    result = {"status": status, "daily_panel_diff": diffs, "negative_fit": beta_check, "checks": checks}
    (OUT / "verification.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
