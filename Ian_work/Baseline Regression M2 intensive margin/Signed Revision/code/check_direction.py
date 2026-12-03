#!/usr/bin/env python3
"""Direction-specific checks: signed vs absolute size by Du/Dd."""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
MODULE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code/lib"))
from bridge import absorb, ols_cluster

FE = ["company", "decision_quarter", "horizon_bin"]
LB = ["11-15", "16-21", "22-42", "43-63", "64-105", "106-147", "148+"]
LBD = [f"Lbin_{x}" for x in LB]
C = ["Gplus", "Gminus", "prior_log", "Rplus", "Rminus", "Bplus", "Bminus", "vol_z"]
T = ["Zcumplus", "Zcumminus"] + LBD + C
d = pd.read_csv(MODULE / "output/signed_revision_sample.csv.gz", parse_dates=["date"])
for x in LB:
    d[f"Lbin_{x}"] = (d["Lbin"].astype(str) == x).astype(int)
d["absY"] = d["Y"].abs()
d["D"] = d["Du"] + d["Dd"]

def fit(sub, outcome, label):
    dd = d[sub].dropna(subset=T + [outcome]).copy()
    Xa, levels = absorb(dd, T + [outcome], FE)
    X = np.column_stack([np.ones(len(dd)), Xa[:, :-1]])
    y = Xa[:, -1]
    r = ols_cluster(y, X, dd, FE, ["date"], levels)
    return {"label": label, "n": int(r["n"]), "dates": int(dd["date"].nunique()),
            "bZplus": float(r["beta"][1]), "tZplus": float(r["t"][1]),
            "bZminus": float(r["beta"][2]), "tZminus": float(r["t"][2])}

rows = [
    fit(d["D"] == 1, "Y", "signed_D1"),
    fit(d["Du"] == 1, "Y", "signed_Du1"),
    fit(d["Dd"] == 1, "Y", "signed_Dd1"),
    fit(d["D"] == 1, "absY", "abs_D1"),
    fit(d["Du"] == 1, "absY", "abs_Du1"),
    fit(d["Dd"] == 1, "absY", "abs_Dd1"),
]
out = pd.DataFrame(rows)
out.to_csv(MODULE / "Signed Revision/output/direction_checks.csv", index=False)
print(out.round(3).to_string(index=False))
