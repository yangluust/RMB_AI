#!/usr/bin/env python3
"""Estimate S0-S3 on cleaned revision directions.

S0 must reproduce E_clean_dir_* before S1-S3 are saved.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

MODULE = Path(__file__).resolve().parents[1]
ROOT = MODULE.parent
sys.path.insert(0, str(ROOT / "code/lib"))
from bridge import absorb, ols_cluster  # noqa: E402

SPEC_CFG = json.loads((MODULE / "config/specs.json").read_text())
PARENT = ROOT / SPEC_CFG["parent"]
VALIDATION_RESULTS = ROOT / SPEC_CFG["validation_results"]
REGRESSORS = MODULE / "output/regressors/parent_with_regressors.csv.gz"
OUT = MODULE / "output/results"
OUT.mkdir(parents=True, exist_ok=True)

FE = SPEC_CFG["fixed_effects"]
CONTROLS = SPEC_CFG["controls"]
OUTCOMES = SPEC_CFG["outcomes"]
LBIN = SPEC_CFG["lbin_labels"]
LBD = [f"Lbin_{x}" for x in LBIN[1:]]
SPLINE = [f"L_spline_{i}" for i in range(1, 6)]
KINK = ["Wplus", "Xplus", "Wminus", "Xminus"]
VALIDATION = SPEC_CFG["validation_models"]

SPECS = {
    "S0_cleaned_replication": {"L": LBD, "C": ["Zcumplus", "Zcumminus"],
                               "purpose": "cleaned extensive M2 replication"},
    "S1_lspline_only": {"L": SPLINE, "C": ["Zcumplus", "Zcumminus"],
                        "purpose": "L-spline + linear C"},
    "S2_kinkC_only": {"L": LBD, "C": KINK, "purpose": "Lbin + kink C"},
    "S3_both": {"L": SPLINE, "C": KINK, "purpose": "L-spline + kink C"},
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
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
    names = res["names"]
    idx = {n: i for i, n in enumerate(names)}
    R = np.zeros((len(restrictions), len(names)))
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
    parent_cols = ["date", "company", "target_id", "decision_quarter", "horizon_bin",
                   "D", "Du", "Dd", "Du_clean", "Dd_clean", "direction_changed",
                   "cleaned_available", "base_sample", "lbin_ok"] + CONTROLS
    parent = pd.read_csv(PARENT, usecols=parent_cols, parse_dates=["date"])
    reg = pd.read_csv(REGRESSORS, parse_dates=["date"])
    keys = ["date", "company", "target_id"]
    df = parent.merge(reg, on=keys, how="inner", validate="one_to_one", suffixes=("", "_reg"))
    if len(df) != len(parent):
        raise ValueError("regressor merge changed the parent row count")
    df = df[df["analysis_sample"].astype(bool)].copy()
    df["Dminus_clean"] = df["Du_clean"] - df["Dd_clean"]
    for lab in LBIN[1:]:
        df[f"Lbin_{lab}"] = (df["Lbin"].astype(str) == lab).astype(int)

    both = df["Du_clean"].eq(1) & df["Dd_clean"].eq(1)
    if both.any():
        raise ValueError("a row is both cleaned up and cleaned down")
    inactive = df["D"].eq(0)
    if not np.allclose(df.loc[inactive, ["Du_clean", "Dd_clean"]].to_numpy(float), 0.0):
        raise ValueError("inaction row has a cleaned direction")
    flip_up = df["direction_changed"].eq(1) & df["Du"].eq(1)
    flip_down = df["direction_changed"].eq(1) & df["Dd"].eq(1)
    if not (df.loc[flip_up, "Dd_clean"].eq(1) & df.loc[flip_up, "Du_clean"].eq(0)).all():
        raise ValueError("raw up to cleaned down was not classified as down")
    if not (df.loc[flip_down, "Du_clean"].eq(1) & df.loc[flip_down, "Dd_clean"].eq(0)).all():
        raise ValueError("raw down to cleaned up was not classified as up")
    for col in ["Zcumplus", "Zcumminus"] + KINK + SPLINE + LBD + CONTROLS + OUTCOMES:
        if col not in df.columns:
            raise ValueError(f"missing {col}")
    return df.reset_index(drop=True)


def classification_audit(df: pd.DataFrame) -> dict:
    d1 = df["D"].eq(1)
    return {
        "n": int(len(df)),
        "dates": int(df["date"].nunique()),
        "revisions": int(d1.sum()),
        "Du_clean": int(df["Du_clean"].sum()),
        "Dd_clean": int(df["Dd_clean"].sum()),
        "raw_Du": int(df.loc[d1, "Du"].sum()),
        "raw_Dd": int(df.loc[d1, "Dd"].sum()),
        "direction_changed": int(df.loc[d1, "direction_changed"].sum()),
        "raw_up_to_cleaned_down": int((df["direction_changed"].eq(1) & df["Du"].eq(1)).sum()),
        "raw_down_to_cleaned_up": int((df["direction_changed"].eq(1) & df["Dd"].eq(1)).sum()),
    }


def main() -> None:
    df = load()
    audit = classification_audit(df)
    print(f"analysis sample: n={audit['n']} dates={audit['dates']} "
          f"Du_clean={audit['Du_clean']} Dd_clean={audit['Dd_clean']} "
          f"flips={audit['direction_changed']}")

    saved_all = json.loads(VALIDATION_RESULTS.read_text())
    s0 = {}
    exposure = SPECS["S0_cleaned_replication"]["C"] + SPECS["S0_cleaned_replication"]["L"]
    max_diff = 0.0
    diffs = {}
    for oc in OUTCOMES:
        s0[oc] = fit(df, oc, exposure)
        saved = saved_all["models"][VALIDATION[oc]]["params"]
        if set(s0[oc]["params"]) != set(saved):
            raise SystemExit(f"S0 term set differs for {oc}")
        for t, b in s0[oc]["params"].items():
            d = abs(b - float(saved[t]))
            max_diff = max(max_diff, d)
            diffs[f"{oc}:{t}"] = d
        if int(saved_all["models"][VALIDATION[oc]]["n"]) != s0[oc]["n"]:
            raise SystemExit(f"S0 sample size differs for {oc}")
    validation = {
        "tolerance": 1e-8,
        "max_abs_diff": float(max_diff),
        "passed": bool(max_diff < 1e-8),
        "reference": VALIDATION,
        "n": audit["n"],
        "dates": audit["dates"],
        "top_diffs": dict(sorted(diffs.items(), key=lambda kv: -kv[1])[:10]),
    }
    (OUT / "s0_validation.json").write_text(json.dumps(validation, indent=1) + "\n")
    print(f"S0 validation: max|diff|={max_diff:.3e} passed={validation['passed']}")
    if not validation["passed"]:
        raise SystemExit("S0 does not reproduce the cleaned extensive M2; aborting")

    all_results = {"S0_cleaned_replication": s0}
    for spec in ["S1_lspline_only", "S2_kinkC_only", "S3_both"]:
        all_results[spec] = {}
        for oc in OUTCOMES:
            all_results[spec][oc] = fit(df, oc, SPECS[spec]["C"] + SPECS[spec]["L"])

    rows = []
    for spec, res_by_oc in all_results.items():
        outdir = OUT / spec
        outdir.mkdir(parents=True, exist_ok=True)
        payload = {
            "spec": spec,
            "purpose": SPECS[spec]["purpose"],
            "exposure_terms": SPECS[spec]["C"] + SPECS[spec]["L"],
            "controls": CONTROLS,
            "fe": FE,
            "cluster": ["date"],
            "consensus_c": SPEC_CFG["consensus_c"],
            "sample": audit,
            "results": {oc: {k: v for k, v in r.items() if k != "cov"} for oc, r in res_by_oc.items()},
        }
        (outdir / "results.json").write_text(json.dumps(payload, indent=1) + "\n")
        for oc, r in res_by_oc.items():
            for t in r["names"]:
                rows.append({"spec": spec, "outcome": oc, "term": t,
                             "estimate": r["params"][t], "se": r["bse"][t],
                             "t": r["tvalues"][t], "p": r["pvalues"][t],
                             "n": r["n"], "dates": r["dates"], "r2_within": r["r2_within"]})
    pd.DataFrame(rows).to_csv(OUT / "coefficients_all.csv", index=False)

    tests = []
    for spec in ["S2_kinkC_only", "S3_both"]:
        for oc in OUTCOMES:
            r = all_results[spec][oc]
            named = {
                "neg_within_zero": (wald(r, [{"Wminus": 1.0}]), True, "primary: within-band slope is zero, negative side"),
                "neg_extra_zero": (wald(r, [{"Xminus": 1.0}]), True, "primary: extra beyond-band slope is zero, negative side"),
                "neg_no_kink": (wald(r, [{"Wminus": 1.0, "Xminus": -1.0}]), True, "primary: no kink, negative side"),
                "pos_within_zero": (wald(r, [{"Wplus": 1.0}]), False, "descriptive: positive side"),
                "pos_extra_zero": (wald(r, [{"Xplus": 1.0}]), False, "descriptive: positive side"),
                "pos_no_kink": (wald(r, [{"Wplus": 1.0, "Xplus": -1.0}]), False, "descriptive: positive side"),
                "joint_within_zero": (wald(r, [{"Wplus": 1.0}, {"Wminus": 1.0}]), False, "both sides; descriptive"),
                "joint_extra_zero": (wald(r, [{"Xplus": 1.0}, {"Xminus": 1.0}]), False, "both sides; descriptive"),
            }
            for label, (test, primary, note) in named.items():
                tests.append({"spec": spec, "outcome": oc, "test": label,
                              "stat": test["stat"], "df": test["df"], "p": test["p"],
                              "primary": primary, "note": note})
    tests_df = pd.DataFrame(tests)
    tests_df.to_csv(OUT / "kink_tests.csv", index=False)

    compact = []
    for spec in SPECS:
        for oc in OUTCOMES:
            r = all_results[spec][oc]
            terms = ["Zcumplus", "Zcumminus"] if spec in ("S0_cleaned_replication", "S1_lspline_only") else KINK
            for t in terms:
                compact.append({"spec": spec, "outcome": oc, "term": t,
                                "estimate": r["params"][t], "se": r["bse"][t],
                                "t": r["tvalues"][t], "p": r["pvalues"][t]})
    pd.DataFrame(compact).to_csv(OUT / "key_coefficients.csv", index=False)

    metadata = {
        "run_at": datetime.now().isoformat(timespec="seconds"),
        "sample": audit,
        "consensus_c": SPEC_CFG["consensus_c"],
        "inputs": {
            "parent": str(PARENT.relative_to(ROOT)),
            "parent_sha256": sha256(PARENT),
            "regressors_sha256": sha256(REGRESSORS),
            "validation_results_sha256": sha256(VALIDATION_RESULTS),
            "code_sha256": sha256(Path(__file__)),
        },
        "specs": {k: {"purpose": v["purpose"], "terms": v["C"] + v["L"]} for k, v in SPECS.items()},
        "s0_validation": validation,
        "primary_kink_test": "negative side",
        "rescaling": "extensive coefficients are not multiplied by (1-c)",
    }
    (OUT / "run_metadata.json").write_text(json.dumps(metadata, indent=1) + "\n")

    print("\nS0 cleaned replication:")
    for oc in OUTCOMES:
        print(" ", oc, " ".join(
            f"{t}={s0[oc]['params'][t]: .6f}(t={s0[oc]['tvalues'][t]: .2f})"
            for t in ["Zcumplus", "Zcumminus"]))
    print("\nS3 kink:")
    for oc in OUTCOMES:
        r = all_results["S3_both"][oc]
        print(" ", oc, " ".join(
            f"{t}={r['params'][t]: .6f}(t={r['tvalues'][t]: .2f})" for t in KINK))
    print("\nPrimary negative-side kink tests:")
    print(tests_df[tests_df.primary][["spec", "outcome", "test", "p"]].to_string(index=False))
    print(f"saved {OUT}")


if __name__ == "__main__":
    main()
