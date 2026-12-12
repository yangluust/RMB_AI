#!/usr/bin/env python3
"""Model-free binned profile of cleaned revision rates by |Z| / c(1.96)."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[2]
OUT = BASE / "robustness check/output"
OUT.mkdir(parents=True, exist_ok=True)
CFG = json.loads((BASE / "robustness check/config/robustness.json").read_text())

spec = importlib.util.spec_from_file_location("rm", BASE / "code/run_models.py")
rm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rm)

EDGES = [0.0, 0.5, 1.0, 1.5, 2.0, 3.0, np.inf]
LABELS = ["[0,0.5)", "[0.5,1)", "[1,1.5)", "[1.5,2)", "[2,3)", "[3,inf)"]


def cluster_mean(d: pd.DataFrame, outcome: str) -> tuple[float, float, int, int]:
    n = len(d)
    if n == 0:
        return np.nan, np.nan, 0, 0
    p = float(d[outcome].mean())
    g = d.groupby("date")[outcome].agg(["sum", "count"])
    G = len(g)
    if G <= 1:
        return p, np.nan, n, G
    u = g["sum"] - p * g["count"]
    var = (G / (G - 1.0)) * float(np.sum(u**2)) / (n**2)
    return p, float(np.sqrt(max(var, 0.0))), n, G


def main() -> None:
    df = rm.load()
    c = df["knot_z"].to_numpy(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        df["ratio_neg"] = np.where(c > 0, df["Zminus"].to_numpy(float) / c, np.inf)
        df["ratio_pos"] = np.where(c > 0, df["Zplus"].to_numpy(float) / c, np.inf)
    rows = []
    for side, ratio_col in [("negative", "ratio_neg"), ("positive", "ratio_pos")]:
        df["bin"] = pd.cut(df[ratio_col], bins=EDGES, labels=LABELS, right=False, include_lowest=True)
        for oc in CFG["outcomes"]:
            for lab in LABELS:
                d = df[df["bin"] == lab]
                p, se, n, G = cluster_mean(d, oc)
                rows.append({
                    "side": side, "outcome": oc, "bin": lab,
                    "n": n, "dates": G, "mean": p, "se_cluster": se,
                    "ci_low": p - 1.96 * se if np.isfinite(se) else np.nan,
                    "ci_high": p + 1.96 * se if np.isfinite(se) else np.nan,
                })
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "binned_profile.csv", index=False)
    print(out[out.outcome == CFG["outcomes"][0]].to_string(index=False))
    print(f"saved {OUT / 'binned_profile.csv'}")


if __name__ == "__main__":
    main()
