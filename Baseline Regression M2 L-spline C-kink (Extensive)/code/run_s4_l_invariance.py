#!/usr/bin/env python3
"""S4: negative-side L-invariance of the kink slopes.

Pre-specified coarse duration groups: 1-15, 16-42, 43-105, 106+.
Only the negative side is used (positive side is appendix; X+ is empty above L=42).
Model:
  Y = sum_g [b1g W^- + b2g X^-] 1{L in g} + spline(L) + controls + FE
Tests: within slopes equal, extra slopes equal, joint equality, and per-group zero.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "output/results/S4_l_invariance"
OUT.mkdir(parents=True, exist_ok=True)

spec = importlib.util.spec_from_file_location("rm", BASE / "code/run_models.py")
rm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rm)

GROUPS = [("g1_15", "1-15", 0, 15), ("g16_42", "16-42", 15, 42),
          ("g43_105", "43-105", 42, 105), ("g106p", "106+", 105, np.inf)]
LABELS = [g[1] for g in GROUPS]
OUTCOMES = ["Du", "Dd", "Dminus"]


def main() -> None:
    df = rm.load()
    df["Lgroup"] = pd.cut(df["L"], bins=[0, 15, 42, 105, np.inf],
                          labels=LABELS, right=True, include_lowest=True)
    terms = []
    for key, lab, *_ in GROUPS:
        df[f"Wminus_{key}"] = df["Wminus"] * (df["Lgroup"] == lab).astype(float)
        df[f"Xminus_{key}"] = df["Xminus"] * (df["Lgroup"] == lab).astype(float)
        terms += [f"Wminus_{key}", f"Xminus_{key}"]
    # Group-specific baseline dummies: without these, the group-specific slopes
    # absorb level differences across duration groups (especially short spells).
    for key, lab, *_ in GROUPS[1:]:
        df[f"Lgroup_{key}"] = (df["Lgroup"] == lab).astype(float)
        terms.append(f"Lgroup_{key}")
    terms += rm.SPLINE

    # group support
    support = (df.groupby("Lgroup", observed=False)
                 .agg(n=("L", "size"), outside=("Xminus", lambda x: float((x > 0).mean())),
                      mean_L=("L", "mean"), max_L=("L", "max"))
                 .reset_index())
    support.to_csv(OUT / "group_support.csv", index=False)

    all_res = {}
    est_rows, test_rows = [], []
    for oc in OUTCOMES:
        r = rm.fit(df, oc, terms)
        all_res[oc] = {k: v for k, v in r.items() if k != "cov"}
        for key, lab, *_ in GROUPS:
            b1 = r["params"][f"Wminus_{key}"]
            b2 = r["params"][f"Xminus_{key}"]
            est_rows.append({
                "outcome": oc, "group": lab,
                "beta1": b1, "se1": r["bse"][f"Wminus_{key}"],
                "t1": r["tvalues"][f"Wminus_{key}"], "p1": r["pvalues"][f"Wminus_{key}"],
                "beta2": b2, "se2": r["bse"][f"Xminus_{key}"],
                "t2": r["tvalues"][f"Xminus_{key}"], "p2": r["pvalues"][f"Xminus_{key}"],
                "total_beyond": b1 + b2,
            })

        # equality restrictions relative to g1_15
        within_eq = []
        extra_eq = []
        for key, *_ in GROUPS[1:]:
            within_eq.append({f"Wminus_g1_15": 1.0, f"Wminus_{key}": -1.0})
            extra_eq.append({f"Xminus_g1_15": 1.0, f"Xminus_{key}": -1.0})
        joint_eq = within_eq + extra_eq
        total_eq = [{f"Wminus_g1_15": 1.0, f"Xminus_g1_15": 1.0,
                     f"Wminus_{key}": -1.0, f"Xminus_{key}": -1.0} for key, *_ in GROUPS[1:]]
        for label, restr in [("within_equal", within_eq), ("extra_equal", extra_eq),
                             ("joint_equal", joint_eq), ("total_equal", total_eq)]:
            w = rm.wald(r, restr)
            test_rows.append({"outcome": oc, "test": label, "stat": w["stat"],
                              "df": w["df"], "p": w["p"]})
        for key, lab, *_ in GROUPS:
            for label, term in [("within_zero", f"Wminus_{key}"), ("extra_zero", f"Xminus_{key}")]:
                w = rm.wald(r, [{term: 1.0}])
                test_rows.append({"outcome": oc, "test": f"{label}_{lab}",
                                  "stat": w["stat"], "df": w["df"], "p": w["p"]})

    pd.DataFrame(est_rows).to_csv(OUT / "group_estimates.csv", index=False)
    pd.DataFrame(test_rows).to_csv(OUT / "tests.csv", index=False)
    (OUT / "results.json").write_text(json.dumps({
        "spec": "S4_l_invariance_negative_only",
        "groups": LABELS,
        "outcomes": OUTCOMES,
        "sample_n": int(len(df)), "dates": int(df["date"].nunique()),
        "terms": terms,
        "results": all_res,
        "note": "negative side only; positive side omitted because X+ is empty for L>42",
    }, indent=1))

    print("group support:")
    print(support.to_string(index=False))
    print("\ngroup estimates (negative side):")
    print(pd.DataFrame(est_rows)[["outcome", "group", "beta1", "t1", "beta2", "t2", "total_beyond"]]
          .to_string(index=False))
    print("\nequality tests:")
    print(pd.DataFrame(test_rows)[pd.DataFrame(test_rows).test.isin(
        ["within_equal", "extra_equal", "joint_equal", "total_equal"])].to_string(index=False))
    print(f"saved {OUT}")


if __name__ == "__main__":
    main()
