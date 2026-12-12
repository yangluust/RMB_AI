#!/usr/bin/env python3
"""Estimate one of the M1-M4 diagnostic models on the shared parent."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
MODULE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code/lib"))
from bridge import absorb, ols_cluster

FE = ["company", "decision_quarter", "horizon_bin"]
CONTROLS = ["Gplus", "Gminus", "prior_log", "Rplus", "Rminus", "Bplus", "Bminus", "vol_z"]
LBIN_LABELS = ["1-10", "11-15", "16-21", "22-42", "43-63", "64-105", "106-147", "148+"]
REF = "1-10"
LBD = [f"Lbin_{x}" for x in LBIN_LABELS if x != REF]
MODELS = {
    "M1": {"folder": "M1 Cumulative Z", "terms": ["Zcumplus", "Zcumminus"]},
    "M2": {"folder": "M2 Cumulative Z plus L", "terms": ["Zcumplus", "Zcumminus"] + LBD},
    "M3": {"folder": "M3 Daily Z plus L", "terms": ["Zdailyplus", "Zdailyminus"] + LBD},
    "M4": {"folder": "M4 L only", "terms": LBD},
}


def fit(df: pd.DataFrame, outcome: str, terms: list[str]) -> dict:
    cols = ["Du", "Dd", "D", "Y"] if outcome == "Dminus" else []
    d = df.dropna(subset=terms + [outcome]).copy()
    Xa, levels = absorb(d, terms + [outcome], FE)
    X = np.column_stack([np.ones(len(d)), Xa[:, :-1]])
    y = Xa[:, -1]
    res = ols_cluster(y, X, d, FE, ["date"], levels)
    fitted = X @ res["beta"]
    ssr = float(np.sum((y - fitted) ** 2))
    sst = float(np.sum(y ** 2))
    return {
        "n": int(res["n"]), "dates": int(d["date"].nunique()), "clusters": int(res["clusters"]),
        "r2_within": 1.0 - ssr / sst if sst > 0 else np.nan,
        "params": {t: float(b) for t, b in zip(["const"] + terms, res["beta"])},
        "bse": {t: float(b) for t, b in zip(["const"] + terms, res["se"])},
        "tvalues": {t: float(b) for t, b in zip(["const"] + terms, res["t"])},
        "pvalues": {t: float(b) for t, b in zip(["const"] + terms, res["p"])},
    }


def main(model: str) -> None:
    if model not in MODELS:
        raise SystemExit(f"unknown model {model}")
    cfg = json.loads((MODULE / "config/diagnostics.json").read_text())
    df = pd.read_csv(MODULE / cfg["output"], parse_dates=["date"])
    if model == "M1":
        df = df[df["base_sample"]].copy()
        sample_rule = "base sample (Zcum + controls; old-baseline window)"
    elif model == "M3":
        df = df[df["base_sample"] & df["lbin_ok"] & df["zdaily_ok"]].copy()
        sample_rule = "base sample with Lbin and daily Z available"
    else:
        df = df[df["base_sample"] & df["lbin_ok"]].copy()
        sample_rule = "base sample with Lbin available"
    for lab in LBIN_LABELS[1:]:
        df[f"Lbin_{lab}"] = (df["Lbin"].astype(str) == lab).astype(int)
    df["Dminus"] = df["Du"] - df["Dd"]
    exposure_terms = MODELS[model]["terms"]
    terms = exposure_terms + CONTROLS
    missing = [c for c in CONTROLS if c not in terms]
    if missing:
        raise ValueError(f"{model}: missing required controls {missing}")

    results = {k: fit(df, k, terms) for k in ["Du", "Dd", "Dminus"]}
    derived = {t: results["Du"]["params"][t] - results["Dd"]["params"][t] for t in ["const"] + terms}
    results["Du_minus_Dd_derived"] = {
        "n": results["Du"]["n"], "dates": results["Du"]["dates"],
        "params": derived, "bse": {}, "tvalues": {}, "pvalues": {}, "r2_within": np.nan,
        "max_abs_diff_vs_direct": float(max(abs(derived[t] - results["Dminus"]["params"][t]) for t in derived)),
    }

    outdir = MODULE / MODELS[model]["folder"] / "output"
    outdir.mkdir(parents=True, exist_ok=True)
    payload = {
        "model": model, "terms": exposure_terms, "controls": CONTROLS,
        "fit_terms": terms,
        "lbin_reference": REF, "sample_rule": sample_rule,
        "sample": {"n": int(len(df)), "dates": int(df["date"].nunique()),
                   "first": str(df["date"].min().date()), "last": str(df["date"].max().date())},
        "results": results,
    }
    (outdir / "results.json").write_text(json.dumps(payload, indent=1))
    rows = []
    for outcome, m in results.items():
        for t in ["const"] + terms:
            rows.append({"model": model, "outcome": outcome, "term": t,
                         "estimate": m["params"].get(t), "se": m["bse"].get(t),
                         "t": m["tvalues"].get(t), "p": m["pvalues"].get(t), "n": m["n"]})
    pd.DataFrame(rows).to_csv(outdir / "coefficients.csv", index=False)
    print(f"{model}: n={len(df)} dates={df['date'].nunique()}")
    for oc in ["Du", "Dd", "Dminus"]:
        m = results[oc]
        zterms = [t for t in terms if t.startswith("Z")]
        print(f"  {oc:7s} " + " ".join(f"{t}={m['params'][t]: .5f}(t={m['tvalues'][t]: .2f})" for t in zterms))
    if model in ("M2", "M3", "M4"):
        m = results["Du"]
        print("  Lbin(Du): " + " ".join(f"{t}={m['params'][t]: .5f}(t={m['tvalues'][t]: .2f})" for t in LBD))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, choices=list(MODELS))
    args = parser.parse_args()
    main(args.model)
