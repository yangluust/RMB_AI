#!/usr/bin/env python3
"""Estimate S0-S3 for the extensive-margin M2 L-spline / C-kink extension.

S0 is an exact M2 replication and a hard validation gate.
S1: L-spline + linear C.
S2: Lbin + kink C.
S3: L-spline + kink C (main).
Primary kink test: negative side. Positive side is appendix/descriptive.
"""
from __future__ import annotations

import json
import sys
import hashlib
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

MODULE = Path(__file__).resolve().parents[1]
ROOT = MODULE.parent
sys.path.insert(0, str(ROOT / "code/lib"))
from bridge import absorb, ols_cluster  # noqa: E402

PARENT = ROOT / "Baseline Regression extensive margin/output/parent_diagnostics.csv.gz"
M2_RESULTS = ROOT / "Baseline Regression extensive margin/M2 Cumulative Z plus L/output/results.json"
REGRESSORS = MODULE / "output/regressors/parent_with_regressors.csv.gz"
OUT = MODULE / "output/results"
OUT.mkdir(parents=True, exist_ok=True)

FE = ["company", "decision_quarter", "horizon_bin"]
CONTROLS = ["Gplus", "Gminus", "prior_log", "Rplus", "Rminus", "Bplus", "Bminus", "vol_z"]
LBIN = ["1-10", "11-15", "16-21", "22-42", "43-63", "64-105", "106-147", "148+"]
LBD = [f"Lbin_{x}" for x in LBIN[1:]]
SPLINE = [f"L_spline_{i}" for i in range(1, 6)]
KINK = ["Wplus", "Xplus", "Wminus", "Xminus"]

SPECS = {
    "S0_m2_replication": {"L": LBD, "C": ["Zcumplus", "Zcumminus"], "purpose": "M2 replication"},
    "S1_lspline_only": {"L": SPLINE, "C": ["Zcumplus", "Zcumminus"], "purpose": "L-spline + linear C"},
    "S2_kinkC_only": {"L": LBD, "C": KINK, "purpose": "Lbin + kink C"},
    "S3_both": {"L": SPLINE, "C": KINK, "purpose": "L-spline + kink C"},
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def fit(df: pd.DataFrame, outcome: str, exposure_terms: list[str]) -> dict:
    terms = exposure_terms + CONTROLS
    d = df.dropna(subset=terms + [outcome]).copy()
    Xa, levels = absorb(d, terms + [outcome], FE)
    X = np.column_stack([np.ones(len(d)), Xa[:, :-1]])
    y = Xa[:, -1]
    res = ols_cluster(y, X, d, FE, ["date"], levels)
    fitted = X @ res["beta"]
    ssr = float(np.sum((y - fitted) ** 2))
    sst = float(np.sum(y**2))
    names = ["const"] + terms
    return {
        "n": int(res["n"]), "dates": int(d["date"].nunique()), "clusters": int(res["clusters"]),
        "r2_within": 1.0 - ssr / sst if sst > 0 else np.nan,
        "names": names,
        "params": {t: float(b) for t, b in zip(names, res["beta"])},
        "bse": {t: float(b) for t, b in zip(names, res["se"])},
        "tvalues": {t: float(b) for t, b in zip(names, res["t"])},
        "pvalues": {t: float(b) for t, b in zip(names, res["p"])},
        "cov": res["cov"],
    }


def wald(res: dict, restrictions: list[dict[str, float]]) -> dict:
    """Wald test R beta = 0; restrictions is a list of {term: weight}."""
    names = res["names"]
    idx = {n: i for i, n in enumerate(names)}
    k = len(names)
    R = np.zeros((len(restrictions), k))
    for i, restr in enumerate(restrictions):
        for term, weight in restr.items():
            R[i, idx[term]] = weight
    beta = np.array([res["params"][n] for n in names])
    cov = res["cov"]
    diff = R @ beta
    V = R @ cov @ R.T
    stat = float(diff @ np.linalg.pinv(V) @ diff)
    df = int(np.linalg.matrix_rank(V))
    p = float(stats.chi2.sf(stat, df)) if df > 0 else np.nan
    return {"stat": stat, "df": df, "p": p}


def load() -> pd.DataFrame:
    parent = pd.read_csv(
        PARENT,
        usecols=["date", "company", "target_id", "decision_quarter", "horizon_bin",
                 "Du", "Dd", "base_sample", "lbin_ok"] + CONTROLS,
        parse_dates=["date"],
    )
    reg = pd.read_csv(REGRESSORS, parse_dates=["date"])
    keys = ["date", "company", "target_id"]
    df = parent.merge(reg, on=keys, how="left", validate="one_to_one", suffixes=("", "_reg"))
    if df["analysis_sample"].isna().any():
        raise ValueError("regressor merge lost rows")
    df = df[df["analysis_sample"]].copy()
    df["Dminus"] = df["Du"] - df["Dd"]
    # Rebuild Lbin dummies from Lbin to exactly match M2 (do not trust merge order).
    for lab in LBIN[1:]:
        df[f"Lbin_{lab}"] = (df["Lbin"].astype(str) == lab).astype(int)
    for col in ["Zcumplus", "Zcumminus", "Wplus", "Xplus", "Wminus", "Xminus"] + SPLINE + LBD + CONTROLS:
        if col not in df.columns:
            raise ValueError(f"missing {col}")
    return df.reset_index(drop=True)


def main() -> None:
    df = load()
    print(f"analysis sample: n={len(df)} dates={df['date'].nunique()} "
          f"{df['date'].min().date()}..{df['date'].max().date()}")

    # ---------------- S0 validation against saved M2
    m2 = json.loads(M2_RESULTS.read_text())
    s0 = {}
    for oc in ["Du", "Dd", "Dminus"]:
        s0[oc] = fit(df, oc, SPECS["S0_m2_replication"]["C"] + SPECS["S0_m2_replication"]["L"])
    max_diff = 0.0
    diffs = {}
    for oc in ["Du", "Dd", "Dminus"]:
        saved = m2["results"][oc]["params"]
        for t, b in s0[oc]["params"].items():
            d = abs(b - float(saved[t]))
            max_diff = max(max_diff, d)
            diffs[f"{oc}:{t}"] = d
    validation = {
        "tolerance": 1e-8, "max_abs_diff": float(max_diff),
        "passed": bool(max_diff < 1e-8), "n": int(len(df)),
        "dates": int(df["date"].nunique()),
        "top_diffs": dict(sorted(diffs.items(), key=lambda kv: -kv[1])[:10]),
    }
    (OUT / "s0_validation.json").write_text(json.dumps(validation, indent=1))
    print(f"S0 validation: max|diff|={max_diff:.3e} passed={validation['passed']}")
    if not validation["passed"]:
        raise SystemExit("S0 does not reproduce M2; aborting before S1-S3")

    all_results = {"S0_m2_replication": s0}
    for spec in ["S1_lspline_only", "S2_kinkC_only", "S3_both"]:
        all_results[spec] = {}
        for oc in ["Du", "Dd", "Dminus"]:
            all_results[spec][oc] = fit(df, oc, SPECS[spec]["C"] + SPECS[spec]["L"])

    # ---------------- save per-spec results and coefficients
    rows = []
    for spec, res_by_oc in all_results.items():
        outdir = OUT / spec
        outdir.mkdir(parents=True, exist_ok=True)
        payload = {
            "spec": spec, "purpose": SPECS[spec]["purpose"],
            "exposure_terms": SPECS[spec]["C"] + SPECS[spec]["L"],
            "controls": CONTROLS, "fe": FE, "cluster": ["date"],
            "sample": {"n": int(len(df)), "dates": int(df["date"].nunique()),
                       "first": str(df["date"].min().date()), "last": str(df["date"].max().date())},
            "results": {oc: {k: v for k, v in r.items() if k != "cov"} for oc, r in res_by_oc.items()},
        }
        (outdir / "results.json").write_text(json.dumps(payload, indent=1))
        for oc, r in res_by_oc.items():
            for t in r["names"]:
                rows.append({"spec": spec, "outcome": oc, "term": t,
                             "estimate": r["params"][t], "se": r["bse"][t],
                             "t": r["tvalues"][t], "p": r["pvalues"][t],
                             "n": r["n"], "dates": r["dates"], "r2_within": r["r2_within"]})
    pd.DataFrame(rows).to_csv(OUT / "coefficients_all.csv", index=False)

    # ---------------- kink tests
    tests = []
    for spec in ["S2_kinkC_only", "S3_both"]:
        for oc in ["Du", "Dd", "Dminus"]:
            r = all_results[spec][oc]
            neg = {
                "within_zero": wald(r, [{ "Wminus": 1.0 }]),
                "extra_zero": wald(r, [{ "Xminus": 1.0 }]),
                "no_kink": wald(r, [{ "Wminus": 1.0, "Xminus": -1.0 }]),
            }
            pos = {
                "within_zero": wald(r, [{ "Wplus": 1.0 }]),
                "extra_zero": wald(r, [{ "Xplus": 1.0 }]),
                "no_kink": wald(r, [{ "Wplus": 1.0, "Xplus": -1.0 }]),
            }
            joint_within = wald(r, [{"Wplus": 1.0}, {"Wminus": 1.0}])
            joint_extra = wald(r, [{"Xplus": 1.0}, {"Xminus": 1.0}])
            for label, test, primary, note in [
                ("neg_within_zero", neg["within_zero"], True, "primary: no response inside band, negative side"),
                ("neg_extra_zero", neg["extra_zero"], True, "primary: no extra response beyond band, negative side"),
                ("neg_no_kink", neg["no_kink"], True, "primary: no kink, negative side"),
                ("pos_within_zero", pos["within_zero"], False, "appendix: two-episode, underpowered"),
                ("pos_extra_zero", pos["extra_zero"], False, "appendix: two-episode, underpowered"),
                ("pos_no_kink", pos["no_kink"], False, "appendix: two-episode, underpowered"),
                ("joint_within_zero", joint_within, False, "both sides; descriptive"),
                ("joint_extra_zero", joint_extra, False, "both sides; descriptive"),
            ]:
                tests.append({"spec": spec, "outcome": oc, "test": label,
                              "stat": test["stat"], "df": test["df"], "p": test["p"],
                              "primary": primary, "note": note})
    tests_df = pd.DataFrame(tests)
    tests_df.to_csv(OUT / "kink_tests.csv", index=False)

    # ---------------- compact comparison
    compact = []
    for spec in ["S0_m2_replication", "S1_lspline_only", "S2_kinkC_only", "S3_both"]:
        for oc in ["Du", "Dd", "Dminus"]:
            r = all_results[spec][oc]
            if spec in ("S0_m2_replication", "S1_lspline_only"):
                for t in ["Zcumplus", "Zcumminus"]:
                    compact.append({"spec": spec, "outcome": oc, "term": t,
                                    "estimate": r["params"][t], "se": r["bse"][t],
                                    "t": r["tvalues"][t], "p": r["pvalues"][t]})
            else:
                for t in KINK:
                    compact.append({"spec": spec, "outcome": oc, "term": t,
                                    "estimate": r["params"][t], "se": r["bse"][t],
                                    "t": r["tvalues"][t], "p": r["pvalues"][t]})
    pd.DataFrame(compact).to_csv(OUT / "key_coefficients.csv", index=False)

    metadata = {
        "run_at": datetime.now().isoformat(timespec="seconds"),
        "analysis_n": int(len(df)), "analysis_dates": int(df["date"].nunique()),
        "inputs": {"parent": str(PARENT), "parent_sha256": sha256(PARENT),
                   "regressors": str(REGRESSORS), "regressors_sha256": sha256(REGRESSORS),
                   "m2_results": str(M2_RESULTS), "m2_results_sha256": sha256(M2_RESULTS)},
        "specs": {k: {"purpose": v["purpose"], "terms": v["C"] + v["L"]} for k, v in SPECS.items()},
        "s0_validation": validation,
        "primary_kink_test": "negative side",
        "positive_side": "appendix/descriptive; X+>0 is 481 rows, 21 dates, two episodes",
    }
    (OUT / "run_metadata.json").write_text(json.dumps(metadata, indent=1))

    # console summary
    print("\nS0 M2 replication (Du/Dd/Dminus):")
    for oc in ["Du", "Dd", "Dminus"]:
        print(" ", oc, " ".join(f"{t}={s0[oc]['params'][t]: .6f}(t={s0[oc]['tvalues'][t]: .2f})"
                                for t in ["Zcumplus", "Zcumminus"]))
    print("\nS1 L-spline + linear C:")
    for oc in ["Du", "Dd", "Dminus"]:
        r = all_results["S1_lspline_only"][oc]
        print(" ", oc, " ".join(f"{t}={r['params'][t]: .6f}(t={r['tvalues'][t]: .2f})"
                                for t in ["Zcumplus", "Zcumminus"]))
    print("\nS2/S3 kink (negative side primary; positive appendix):")
    for spec in ["S2_kinkC_only", "S3_both"]:
        for oc in ["Du", "Dd", "Dminus"]:
            r = all_results[spec][oc]
            print(f"  {spec:18s} {oc:7s} " + " ".join(
                f"{t}={r['params'][t]: .6f}(t={r['tvalues'][t]: .2f})" for t in KINK))
    print("\nPrimary negative-side kink tests:")
    print(tests_df[(tests_df.primary)][["spec", "outcome", "test", "stat", "df", "p"]].to_string(index=False))
    print(f"\nsaved {OUT}")


if __name__ == "__main__":
    main()
