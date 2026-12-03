#!/usr/bin/env python3
"""Build the D=1 signed-revision sample from the M2 parent."""
from __future__ import annotations
import hashlib, json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
MODULE = Path(__file__).resolve().parents[2]
SRC = ROOT / "Baseline Regression extensive margin/output/parent_diagnostics.csv.gz"
OUT = MODULE / "output"
OUT.mkdir(parents=True, exist_ok=True)

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

d = pd.read_csv(SRC, parse_dates=["date"])
base = d[d["base_sample"]].copy()
s = base[base["D"] == 1].copy()
keep = ["date","company","target_id","decision_quarter","horizon_bin","horizon_fixing_days",
        "Y","Du","Dd","prior_log","Zcumplus","Zcumminus","Lbin",
        "Gplus","Gminus","Rplus","Rminus","Bplus","Bminus","vol_z",
        "basket_zero_filled","bsk_missing_days"]
s = s[keep].sort_values(["date","company","target_id"]).reset_index(drop=True)
s.to_csv(OUT / "signed_revision_sample.csv.gz", index=False, compression={'method': 'gzip', 'mtime': 0})

lb = s.groupby("Lbin", observed=True).agg(rows=("Y","size"), du=("Du","sum"), dd=("Dd","sum"),
                                          revision_days=("date","nunique")).reset_index()
lb["Lbin"] = lb["Lbin"].astype(str)
cov = {
    "source_parent": str(SRC.relative_to(ROOT)),
    "source_sha256": sha256(SRC),
    "base_rows": int(len(base)),
    "base_dates": int(base["date"].nunique()),
    "D1_rows": int(len(s)),
    "D1_dates": int(s["date"].nunique()),
    "du": int(s["Du"].sum()),
    "dd": int(s["Dd"].sum()),
    "first_date": str(s["date"].min().date()),
    "last_date": str(s["date"].max().date()),
    "institutions": int(s["company"].nunique()),
    "quarters": int(s["decision_quarter"].nunique()),
    "horizon_bins": int(s["horizon_bin"].nunique()),
    "Y": {k: float(v) for k, v in s["Y"].describe(percentiles=[.01,.05,.5,.95,.99]).items()},
    "Zcumplus": {k: float(v) for k, v in s["Zcumplus"].describe(percentiles=[.05,.5,.95]).items()},
    "Zcumminus": {k: float(v) for k, v in s["Zcumminus"].describe(percentiles=[.05,.5,.95]).items()},
    "lbin": lb.to_dict(orient="records"),
    "basket_zero_filled_rows": int(s["basket_zero_filled"].sum()),
    "output_sha256": sha256(OUT / "signed_revision_sample.csv.gz"),
}
(OUT / "coverage.json").write_text(json.dumps(cov, indent=1))
(OUT / "sample_metadata.json").write_text(json.dumps({
    "command": "python3.13 Signed Revision/code/build_sample.py",
    "randomness": "none", "source_sha256": cov["source_sha256"],
    "sample_sha256": cov["output_sha256"],
}, indent=1))
print(json.dumps(cov, indent=1))
