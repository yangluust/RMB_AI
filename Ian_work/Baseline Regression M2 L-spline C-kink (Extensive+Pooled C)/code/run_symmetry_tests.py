#!/usr/bin/env python3
"""Secondary symmetry tests for S3 on cleaned directions."""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

MODULE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE / "code"))

from run_models import (  # noqa: E402
    KINK, OUT, PARENT, REGRESSORS, SPLINE, VALIDATION_RESULTS,
    fit, load, sha256, wald,
)

CONFIG = json.loads((MODULE / "config/symmetry_tests.json").read_text())
KNOTS = json.loads((MODULE / "config/knots.json").read_text())
SIGMA_LR_BP = float(KNOTS["sigma_lr_bp"])
OUTCOMES = CONFIG["outcomes"]
K_GRID = [float(k) for k in CONFIG["k_sensitivity"]]
PRIMARY_K = float(CONFIG["primary_band_k"])


def holm(pvals: list[float]) -> list[float]:
    m = len(pvals)
    order = np.argsort(pvals)
    adj = np.empty(m, dtype=float)
    running = 0.0
    for rank, idx in enumerate(order):
        running = max(running, (m - rank) * float(pvals[idx]))
        adj[idx] = min(1.0, running)
    return adj.tolist()


def coef_diff(res: dict, a: str, b: str) -> tuple[float, float]:
    names = res["names"]
    idx = {n: i for i, n in enumerate(names)}
    beta = np.array([res["params"][n] for n in names])
    e = np.zeros(len(names))
    e[idx[a]] = 1.0
    e[idx[b]] = -1.0
    diff = float(e @ beta)
    var = float(e @ res["cov"] @ e)
    return diff, float(np.sqrt(max(var, 0.0)))


def run_tests(res: dict) -> dict:
    out = {
        "sym_within": wald(res, [{"Wplus": 1.0, "Wminus": -1.0}]),
        "sym_extra": wald(res, [{"Xplus": 1.0, "Xminus": -1.0}]),
    }
    out["diff_within"], out["se_within"] = coef_diff(res, "Wplus", "Wminus")
    out["diff_extra"], out["se_extra"] = coef_diff(res, "Xplus", "Xminus")
    return out


def build_k(df: pd.DataFrame, k: float) -> pd.DataFrame:
    d = df.copy()
    c = k * (SIGMA_LR_BP / 100.0) * np.sqrt(d["m"])
    d["Wplus"] = np.minimum(d["Zplus"], c)
    d["Xplus"] = np.maximum(d["Zplus"] - c, 0.0)
    d["Wminus"] = np.minimum(d["Zminus"], c)
    d["Xminus"] = np.maximum(d["Zminus"] - c, 0.0)
    return d


def support(df: pd.DataFrame, col: str) -> dict:
    m = df[col] > 0
    return {"rows": int(m.sum()), "dates": int(df.loc[m, "date"].nunique())}


def make_row(spec: str, k: float, oc: str, label: str, test: dict,
             diff, se, role: str, frame: pd.DataFrame, note: str,
             p_holm=np.nan) -> dict:
    sup = {c: support(frame, c) for c in ["Wplus", "Xplus", "Wminus", "Xminus"]}
    return {
        "spec": spec, "k": k, "outcome": oc, "test": label,
        "diff": diff, "se": se, "stat": test["stat"], "df": test["df"], "p": test["p"],
        "p_holm": p_holm, "role": role,
        "Wplus_rows": sup["Wplus"]["rows"], "Wplus_dates": sup["Wplus"]["dates"],
        "Xplus_rows": sup["Xplus"]["rows"], "Xplus_dates": sup["Xplus"]["dates"],
        "Wminus_rows": sup["Wminus"]["rows"], "Wminus_dates": sup["Wminus"]["dates"],
        "Xminus_rows": sup["Xminus"]["rows"], "Xminus_dates": sup["Xminus"]["dates"],
        "note": note,
    }


def fmt(x) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return ""
    return f"{x:.4g}"


def main() -> None:
    df = load()
    saved = json.loads((OUT / "S3_both/results.json").read_text())
    s3 = {}
    max_diff = 0.0
    for oc in OUTCOMES:
        r = fit(df, oc, KINK + SPLINE)
        s3[oc] = r
        for term, b in r["params"].items():
            max_diff = max(max_diff, abs(b - float(saved["results"][oc]["params"][term])))
    if max_diff > 1e-8:
        raise SystemExit(f"S3 re-estimation mismatch: max|diff|={max_diff:.3e}")
    print(f"S3 alignment: max|diff|={max_diff:.3e}")

    main_rows = []
    within_ps = {}
    for oc in OUTCOMES:
        tests = run_tests(s3[oc])
        within_ps[oc] = float(tests["sym_within"]["p"])
        main_rows.append(make_row(
            "S3_both", PRIMARY_K, oc, "sym_within", tests["sym_within"],
            tests["diff_within"], tests["se_within"], "secondary_primary", df,
            "S3 at k=1.96; H0: Wplus = Wminus",
        ))
        main_rows.append(make_row(
            "S3_both", PRIMARY_K, oc, "sym_extra", tests["sym_extra"],
            tests["diff_extra"], tests["se_extra"], "descriptive_underpowered", df,
            "S3 at k=1.96; H0: Xplus = Xminus",
        ))
    holm_map = dict(zip(OUTCOMES, holm([within_ps[oc] for oc in OUTCOMES])))
    for row in main_rows:
        if row["test"] == "sym_within":
            row["p_holm"] = float(holm_map[row["outcome"]])
    pd.DataFrame(main_rows).to_csv(OUT / "symmetry_tests.csv", index=False)

    k_rows = []
    for k in K_GRID:
        dk = build_k(df, k)
        for oc in OUTCOMES:
            r = fit(dk, oc, KINK + SPLINE)
            if abs(k - PRIMARY_K) < 1e-12:
                for term, b in r["params"].items():
                    if abs(b - float(saved["results"][oc]["params"][term])) > 1e-8:
                        raise SystemExit(f"k=1.96 build mismatch: {oc} {term}")
            tests = run_tests(r)
            k_rows.append(make_row(
                "S3_both", k, oc, "sym_within", tests["sym_within"],
                tests["diff_within"], tests["se_within"], "k_sensitivity", dk,
                "k changes band/estimand; H0: Wplus = Wminus",
            ))
            k_rows.append(make_row(
                "S3_both", k, oc, "sym_extra", tests["sym_extra"],
                tests["diff_extra"], tests["se_extra"], "k_sensitivity_descriptive", dk,
                "k changes band/estimand; H0: Xplus = Xminus",
            ))
    pd.DataFrame(k_rows).to_csv(OUT / "symmetry_k_sensitivity.csv", index=False)

    support_rows = []
    for k in K_GRID:
        dk = build_k(df, k)
        for col in ["Wplus", "Xplus", "Wminus", "Xminus"]:
            m = dk[col] > 0
            by_date = dk.loc[m].groupby("date")[col].sum()
            total_mass = float(by_date.sum())
            top5_mass = float(by_date.nlargest(5).sum())
            support_rows.append({
                "k": k, "column": col,
                "rows": int(m.sum()), "dates": int(dk.loc[m, "date"].nunique()),
                "total_mass": total_mass,
                "top5_mass": top5_mass,
                "top5_date_share": top5_mass / total_mass if total_mass > 0 else np.nan,
            })
    pd.DataFrame(support_rows).to_csv(OUT / "symmetry_support.csv", index=False)

    xplus = next(r for r in main_rows if r["outcome"] == OUTCOMES[0] and r["test"] == "sym_within")
    meta = {
        "run_at": datetime.now().isoformat(timespec="seconds"),
        "primary_spec": CONFIG["primary_spec"],
        "primary_band_k": PRIMARY_K,
        "primary_test": "sym_within (Wplus = Wminus)",
        "k_grid": K_GRID,
        "outcomes": OUTCOMES,
        "sample": {"n": int(len(df)), "dates": int(df["date"].nunique())},
        "s3_alignment_max_abs_diff": max_diff,
        "Xplus_rows_at_primary_k": xplus["Xplus_rows"],
        "Xplus_dates_at_primary_k": xplus["Xplus_dates"],
        "inputs": {
            "parent_sha256": sha256(PARENT),
            "regressors_sha256": sha256(REGRESSORS),
            "validation_results_sha256": sha256(VALIDATION_RESULTS),
        },
    }
    (OUT / "symmetry_run.json").write_text(json.dumps(meta, indent=1) + "\n")

    md = [
        "# Symmetry tests (secondary)",
        "",
        "S3 on cleaned directions, date-clustered CR1. Re-estimated against "
        f"`output/results/S3_both/results.json` (max|diff|={max_diff:.1e}).",
        "",
        f"At k={PRIMARY_K:g}, X+ > 0 has {xplus['Xplus_rows']} rows and {xplus['Xplus_dates']} dates. "
        "`sym_extra` is descriptive. `sym_within` is the secondary test, with Holm adjustment across the three outcomes.",
        "",
        "## k = 1.96",
        "",
        "| outcome | diff W | se W | p W | p W (Holm) | diff X | se X | p X | X+ rows | X+ dates |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for oc in OUTCOMES:
        w = next(r for r in main_rows if r["outcome"] == oc and r["test"] == "sym_within")
        x = next(r for r in main_rows if r["outcome"] == oc and r["test"] == "sym_extra")
        md.append(
            f"| {oc} | {fmt(w['diff'])} | {fmt(w['se'])} | {fmt(w['p'])} | {fmt(w['p_holm'])} | "
            f"{fmt(x['diff'])} | {fmt(x['se'])} | {fmt(x['p'])} | {w['Xplus_rows']} | {w['Xplus_dates']} |"
        )
    md += ["", "## Small-k sensitivity (within-band test)", "",
           "| k | outcome | diff W | se W | p W | X+ rows | X+ dates |",
           "|---:|---|---:|---:|---:|---:|---:|"]
    for k in K_GRID:
        for oc in OUTCOMES:
            r = next(x for x in k_rows if x["k"] == k and x["outcome"] == oc and x["test"] == "sym_within")
            md.append(
                f"| {k:g} | {oc} | {fmt(r['diff'])} | {fmt(r['se'])} | {fmt(r['p'])} | "
                f"{r['Xplus_rows']} | {r['Xplus_dates']} |"
            )
    md += ["", "Changing k changes the band and the estimand. All k are reported.", ""]
    (MODULE / "SYMMETRY_RESULTS.md").write_text("\n".join(md) + "\n")
    print(f"wrote {MODULE / 'SYMMETRY_RESULTS.md'}")


if __name__ == "__main__":
    main()
