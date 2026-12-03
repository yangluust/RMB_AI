#!/usr/bin/env python3
"""Signed revision size on D=1: M2 right-hand side, intensive margin."""
from __future__ import annotations
import hashlib, json, sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
MODULE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code/lib"))
from bridge import absorb, ols_cluster

OUT = MODULE / "output"
RESULT_OUT = MODULE / "Signed Revision/output"
RESULT_OUT.mkdir(parents=True, exist_ok=True)
SAMPLE = OUT / "signed_revision_sample.csv.gz"
FE = ["company", "decision_quarter", "horizon_bin"]
LB = ["1-10", "11-15", "16-21", "22-42", "43-63", "64-105", "106-147", "148+"]
LBD = [f"Lbin_{x}" for x in LB[1:]]
CONTROLS = ["Gplus", "Gminus", "prior_log", "Rplus", "Rminus", "Bplus", "Bminus", "vol_z"]
TERMS = ["Zcumplus", "Zcumminus"] + LBD + CONTROLS

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

df = pd.read_csv(SAMPLE, parse_dates=["date"])
for lab in LB[1:]:
    df[f"Lbin_{lab}"] = (df["Lbin"].astype(str) == lab).astype(int)
df["Lbin_106plus"] = df["Lbin"].astype(str).isin(["106-147", "148+"]).astype(int)
df["Zplus_x_V"] = df["Zcumplus"] * df["vol_z"]
df["Zminus_x_V"] = df["Zcumminus"] * df["vol_z"]
lo, hi = df["Y"].quantile([.01, .99])
df["Y_winsor"] = df["Y"].clip(lo, hi)

def fit(data, outcome, terms, fe, cluster, label):
    d = data.dropna(subset=terms + [outcome]).copy()
    Xa, levels = absorb(d, terms + [outcome], fe)
    X = np.column_stack([np.ones(len(d)), Xa[:, :-1]])
    y = Xa[:, -1]
    r = ols_cluster(y, X, d, fe, cluster, levels)
    yorig = d[outcome].to_numpy(float)
    sst = float(((yorig - yorig.mean()) ** 2).sum())
    ssr = float((r["resid"] ** 2).sum())
    r2 = 1 - ssr / sst if sst > 0 else np.nan
    r2w = 1 - ssr / float((y ** 2).sum()) if (y ** 2).sum() > 0 else np.nan
    return {
        "label": label, "outcome": outcome, "terms": terms, "fe": fe,
        "cluster": cluster, "n": int(r["n"]), "dates": int(d["date"].nunique()),
        "clusters": int(r["clusters"]), "r2": float(r2), "r2_within": float(r2w),
        "params": {t: float(b) for t, b in zip(["const"] + terms, r["beta"])},
        "bse": {t: float(b) for t, b in zip(["const"] + terms, r["se"])},
        "tvalues": {t: float(b) for t, b in zip(["const"] + terms, r["t"])},
        "pvalues": {t: float(b) for t, b in zip(["const"] + terms, r["p"])},
    }

models = {}
models["main"] = fit(df, "Y", TERMS, FE, ["date"], "main")
models["twoway"] = fit(df, "Y", TERMS, FE, ["date", "company"], "twoway")
models["merged_late"] = fit(df, "Y", ["Zcumplus", "Zcumminus", "Lbin_11-15", "Lbin_16-21",
    "Lbin_22-42", "Lbin_43-63", "Lbin_64-105", "Lbin_106plus"] + CONTROLS, FE, ["date"], "merged_late")
models["winsor"] = fit(df, "Y_winsor", TERMS, FE, ["date"], "winsor")
models["interactions"] = fit(df, "Y", TERMS + ["Zplus_x_V", "Zminus_x_V"], FE, ["date"], "interactions")
models["target_fe"] = fit(df, "Y", TERMS, FE + ["target_id"], ["date"], "target_fe")

rows = []
for name, m in models.items():
    for t in ["const"] + m["terms"]:
        rows.append({"model": name, "term": t, "estimate": m["params"].get(t),
                     "se": m["bse"].get(t), "t": m["tvalues"].get(t),
                     "p": m["pvalues"].get(t), "n": m["n"]})
pd.DataFrame(rows).to_csv(RESULT_OUT / "coefficients.csv", index=False)

payload = {
    "spec": {
        "outcome": "Y = 10000*(log current - log audited prior), bp; D=1",
        "sample": "D=1 from M2 base sample; 4,398 revisions",
        "terms": "Zcum+/Zcum-, Lbin dummies (ref 1-10), G+/G-, prior, R+/R-, B+/B-, V",
        "fe": FE, "cluster": "date, CR1 t(G-1)",
        "inference": "conditional association; no selection correction",
    },
    "sample": {"rows": int(len(df)), "dates": int(df["date"].nunique()),
               "du": int(df["Du"].sum()), "dd": int(df["Dd"].sum()),
               "institutions": int(df["company"].nunique()),
               "quarters": int(df["decision_quarter"].nunique()),
               "first": str(df["date"].min().date()), "last": str(df["date"].max().date()),
               "winsor_bounds": {"p1": float(lo), "p99": float(hi)}},
    "models": models,
    "limitations": [
        "Conditional on D=1; selection is not modelled.",
        "Late Lbin bins are sparse (106-147: 108, 148+: 53 revisions).",
        "Signed size in bp is not directly comparable to probability coefficients in pp.",
        "Conditional associations, not causal effects.",
    ],
}
(RESULT_OUT / "results.json").write_text(json.dumps(payload, indent=1))
(RESULT_OUT / "run_metadata.json").write_text(json.dumps({
    "command": "python3.13 Signed Revision/code/run.py",
    "sample_sha256": sha256(SAMPLE),
    "code_sha256": sha256(Path(__file__)),
    "randomness": "none",
}, indent=1))

for name in ["main", "twoway", "merged_late", "winsor", "interactions", "target_fe"]:
    m = models[name]
    print(f"{name:12s} n={m['n']:5d} dates={m['dates']:4d} "
          f"Z+={m['params']['Zcumplus']: .2f}(t={m['tvalues']['Zcumplus']: .2f}) "
          f"Z-={m['params']['Zcumminus']: .2f}(t={m['tvalues']['Zcumminus']: .2f}) "
          f"R2={m['r2']:.4f}")
