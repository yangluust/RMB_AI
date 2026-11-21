#!/usr/bin/env python3
"""Absolute revision size on D=1/Du=1/Dd=1 + two-part decomposition."""
from __future__ import annotations
import hashlib, json, sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
MODULE = Path(__file__).resolve().parents[2]
ABS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code/lib"))
from bridge import absorb, ols_cluster

OUT = ABS / "output"
OUT.mkdir(parents=True, exist_ok=True)
SAMPLE = MODULE / "output/signed_revision_sample.csv.gz"
COVER = json.loads((MODULE / "output/coverage.json").read_text())
M2 = json.loads((ROOT / "Baseline Regression extensive margin/M2 Cumulative Z plus L/output/results.json").read_text())["results"]

FE = ["company", "decision_quarter", "horizon_bin"]
LB = ["1-10", "11-15", "16-21", "22-42", "43-63", "64-105", "106-147", "148+"]
LBD = [f"Lbin_{x}" for x in LB[1:]]
C = ["Gplus", "Gminus", "prior_log", "Rplus", "Rminus", "Bplus", "Bminus", "vol_z"]
T = ["Zcumplus", "Zcumminus"] + LBD + C

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

df = pd.read_csv(SAMPLE, parse_dates=["date"])
for x in LB[1:]:
    df[f"Lbin_{x}"] = (df["Lbin"].astype(str) == x).astype(int)
df["Lbin_106plus"] = df["Lbin"].astype(str).isin(["106-147", "148+"]).astype(int)
df["absY"] = df["Y"].abs()
df["D"] = df["Du"] + df["Dd"]
df["absY_winsor"] = df["absY"].clip(*df["absY"].quantile([.01, .99]).tolist())

def fit(data, outcome, terms, fe, cluster, label):
    d = data.dropna(subset=terms + [outcome]).copy()
    Xa, levels = absorb(d, terms + [outcome], fe)
    X = np.column_stack([np.ones(len(d)), Xa[:, :-1]])
    y = Xa[:, -1]
    r = ols_cluster(y, X, d, fe, cluster, levels)
    yo = d[outcome].to_numpy(float)
    sst = float(((yo - yo.mean()) ** 2).sum())
    ssr = float((r["resid"] ** 2).sum())
    return {"label": label, "n": int(r["n"]), "dates": int(d["date"].nunique()),
            "clusters": int(r["clusters"]),
            "r2": 1 - ssr / sst if sst > 0 else np.nan,
            "r2_within": 1 - ssr / float((y ** 2).sum()) if (y ** 2).sum() > 0 else np.nan,
            "params": {t: float(b) for t, b in zip(["const"] + terms, r["beta"])},
            "bse": {t: float(b) for t, b in zip(["const"] + terms, r["se"])},
            "tvalues": {t: float(b) for t, b in zip(["const"] + terms, r["t"])},
            "pvalues": {t: float(b) for t, b in zip(["const"] + terms, r["p"])}}

models = {}
models["abs_D1"] = fit(df, "absY", T, FE, ["date"], "abs_D1")
models["abs_Du1"] = fit(df[df["Du"] == 1], "absY", T, FE, ["date"], "abs_Du1")
models["abs_Dd1"] = fit(df[df["Dd"] == 1], "absY", T, FE, ["date"], "abs_Dd1")
models["abs_D1_twoway"] = fit(df, "absY", T, FE, ["date", "company"], "abs_D1_twoway")
models["abs_D1_winsor"] = fit(df, "absY_winsor", T, FE, ["date"], "abs_D1_winsor")
models["abs_D1_merged_late"] = fit(df, "absY",
    ["Zcumplus", "Zcumminus", "Lbin_11-15", "Lbin_16-21", "Lbin_22-42",
     "Lbin_43-63", "Lbin_64-105", "Lbin_106plus"] + C, FE, ["date"], "abs_D1_merged_late")
models["abs_D1_target_fe"] = fit(df, "absY", T, FE + ["target_id"], ["date"], "abs_D1_target_fe")

rows = []
for name, m in models.items():
    for t in m["params"]:
        rows.append({"model": name, "term": t, "estimate": m["params"][t],
                     "se": m["bse"][t], "t": m["tvalues"][t],
                     "p": m["pvalues"][t], "n": m["n"]})
pd.DataFrame(rows).to_csv(OUT / "coefficients.csv", index=False)

# two-part decomposition
base_rows = int(COVER["base_rows"])
D1 = len(df)
P_D = D1 / base_rows
P_u = int(df["Du"].sum()) / base_rows
P_d = int(df["Dd"].sum()) / base_rows
mean_abs_D1 = float(df["absY"].mean())
mean_Yu = float(df.loc[df["Du"] == 1, "Y"].mean())
mean_negYd = float((-df.loc[df["Dd"] == 1, "Y"]).mean())

parts = {}
for sign in ["Zcumplus", "Zcumminus"]:
    bPu = float(M2["Du"]["params"][sign])
    bPd = float(M2["Dd"]["params"][sign])
    bPD = bPu + bPd
    ext_D = bPD * mean_abs_D1
    int_D = P_D * models["abs_D1"]["params"][sign]
    ext_UD = bPu * mean_Yu + bPd * mean_negYd
    int_UD = P_u * models["abs_Du1"]["params"][sign] + P_d * models["abs_Dd1"]["params"][sign]
    parts[sign] = {
        "beta_P_D": bPD, "beta_Pu": bPu, "beta_Pd": bPd,
        "beta_abs_D1": models["abs_D1"]["params"][sign],
        "beta_abs_Du1": models["abs_Du1"]["params"][sign],
        "beta_abs_Dd1": models["abs_Dd1"]["params"][sign],
        "extensive_D": ext_D, "intensive_D": int_D, "total_D": ext_D + int_D,
        "extensive_UD": ext_UD, "intensive_UD": int_UD, "total_UD": ext_UD + int_UD,
        "extensive_share_D": ext_D / (ext_D + int_D) if (ext_D + int_D) != 0 else np.nan,
        "extensive_share_UD": ext_UD / (ext_UD + int_UD) if (ext_UD + int_UD) != 0 else np.nan,
    }

pd.DataFrame([{"sign": s, **v} for s, v in parts.items()]).to_csv(OUT / "two_part.csv", index=False)

payload = {
    "spec": {
        "outcome": "|Y| in bp, D=1/Du=1/Dd=1",
        "terms": "Zcum+/Zcum-, Lbin (ref 1-10), G+/G-, prior, R+/R-, B+/B-, V",
        "fe": FE, "cluster": "date, CR1 t(G-1)",
        "inference": "conditional associations; no selection correction",
    },
    "sample": {"base_rows": base_rows, "D1_rows": D1, "P_D": P_D, "P_u": P_u, "P_d": P_d,
               "mean_abs_D1": mean_abs_D1, "mean_Yu": mean_Yu, "mean_negYd": mean_negYd,
               "dates": int(df["date"].nunique()), "institutions": int(df["company"].nunique())},
    "models": models,
    "two_part": parts,
    "two_part_status": "non-additive at means: the D and Du/Dd totals differ; do not use for inference",
    "limitations": [
        "Conditional on revision; selection not modelled.",
        "Two-part decomposition is a point-estimate descriptive decomposition at sample means; no SE.",
        "Late Lbin bins are sparse.",
        "Conditional associations, not causal effects.",
    ],
}
(OUT / "results.json").write_text(json.dumps(payload, indent=1))
(OUT / "run_metadata.json").write_text(json.dumps({
    "command": "python3.13 Absolute Revision Size/code/run.py",
    "sample_sha256": sha256(SAMPLE),
    "m2_results_sha256": sha256(ROOT / "Baseline Regression extensive margin/M2 Cumulative Z plus L/output/results.json"),
    "code_sha256": sha256(Path(__file__)),
    "randomness": "none",
}, indent=1))

print("models")
for k in ["abs_D1", "abs_Du1", "abs_Dd1"]:
    m = models[k]
    print(f"  {k:8s} n={m['n']:5d} Z+={m['params']['Zcumplus']: .2f}(t={m['tvalues']['Zcumplus']: .2f}) "
          f"Z-={m['params']['Zcumminus']: .2f}(t={m['tvalues']['Zcumminus']: .2f}) R2={m['r2']:.3f}")
print("two-part")
for s in parts:
    p = parts[s]
    print(f"  {s}: total_D={p['total_D']:.3f} (ext={p['extensive_D']:.3f}, int={p['intensive_D']:.3f}, ext_share={p['extensive_share_D']:.3f})")
    print(f"          total_UD={p['total_UD']:.3f} (ext={p['extensive_UD']:.3f}, int={p['intensive_UD']:.3f}, ext_share={p['extensive_share_UD']:.3f})")
