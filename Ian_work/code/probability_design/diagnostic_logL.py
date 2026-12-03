#!/usr/bin/env python3
"""Diagnostic: what happens when log L is added to raw Z+/Z- probability models.

Uses the legacy net-Z parent (232,178 rows) for speed; this is a diagnostic,
not the new baseline. Reads only; writes to output/probability_design.
"""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code/lib"))
from bridge import absorb, ols_cluster

OLD = Path("/Users/ianwang/Desktop/lumpy forecast in CNY:USD")
par = pd.read_csv(OLD / "Baseline Regression 20261015ver net Z/output/common_sample.csv.gz", parse_dates=["date"])
pan = pd.read_csv(OLD / "Fixed Effects: institution, quarter and horizon/output/behavior_fe_panel_h252.csv.gz",
                  usecols=["date", "company", "target_id", "fixing_days_since_previous_forecast_reset"])
pan["date"] = pd.to_datetime(pan["date"])
df = par.merge(pan, on=["date", "company", "target_id"], how="left", validate="one_to_one")
df["L"] = df["fixing_days_since_previous_forecast_reset"]
df["logL"] = np.log1p(df["L"])
df["L2"] = df["L"] ** 2
df["Lbin"] = pd.cut(df["L"], [0, 5, 10, 20, 40, 80, 160, 2000]).astype(str)
CTRL = ["prior_forecast_log", "market_return_abs_100bp", "basket_return_abs_100bp", "volatility_z"]
FE = ["company", "decision_quarter", "horizon_month_21d"]

def fit(outcome, extra, fe=None):
    fe = FE if fe is None else fe
    terms = ["z_plus_100bp", "z_minus_100bp"] + extra + CTRL
    s = df.dropna(subset=terms + [outcome])
    Xa, lv = absorb(s, terms + [outcome], fe)
    r = ols_cluster(Xa[:, -1], Xa[:, :-1], s, fe, ["date"], lv)
    return r, terms

rows = []
for outcome in ["D", "Du", "Dd"]:
    for label, extra, fe in [
        ("no L", [], None),
        ("+ logL", ["logL"], None),
        ("+ L,L2,logL", ["L", "L2", "logL"], None),
        ("+ L-bin FE", [], FE + ["Lbin"]),
    ]:
        r, terms = fit(outcome, extra, fe)
        rows.append({"outcome": outcome, "spec": label,
                     "z_plus": float(r["beta"][0]), "t_plus": float(r["t"][0]),
                     "z_minus": float(r["beta"][1]), "t_minus": float(r["t"][1]),
                     "n": int(r["n"])})
res = pd.DataFrame(rows)
res.to_csv(ROOT / "output/probability_design/logL_diagnostic.csv", index=False)
print(res.round(4).to_string(index=False))
