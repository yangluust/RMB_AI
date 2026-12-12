#!/usr/bin/env python3
"""Write RESULTS.md from the saved estimation files."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

MODULE = Path(__file__).resolve().parents[1]
RES = MODULE / "output/results"
ROB = MODULE / "robustness check/output"


def fnum(x, digits=6) -> str:
    return f"{float(x):.{digits}f}"


def main() -> None:
    meta = json.loads((RES / "run_metadata.json").read_text())
    sample = meta["sample"]
    val = meta["s0_validation"]
    key = pd.read_csv(RES / "key_coefficients.csv")
    tests = pd.read_csv(RES / "kink_tests.csv")
    s4 = pd.read_csv(RES / "S4_l_invariance/tests.csv")
    band = pd.read_csv(ROB / "band_sensitivity.csv")
    sym = pd.read_csv(RES / "symmetry_tests.csv")

    lines = [
        "# Cleaned-direction L-spline C-kink: results",
        "",
        "Generated from `output/results` and `robustness check/output`.",
        f"Consensus weight {meta['consensus_c']}. The noise band is the fixing-deviation band.",
        "Extensive coefficients are probabilities and are not rescaled by 1/(1-c).",
        "",
        "## Sample",
        "",
        "| Item | N |",
        "|---|---:|",
        f"| Analysis rows | {sample['n']:,} |",
        f"| Fixing dates | {sample['dates']:,} |",
        f"| Raw revisions in the analysis sample | {sample['revisions']:,} |",
        f"| Cleaned up / cleaned down | {sample['Du_clean']:,} / {sample['Dd_clean']:,} |",
        f"| Raw up / raw down in this sample | {sample['raw_Du']:,} / {sample['raw_Dd']:,} |",
        f"| Direction changes | {sample['direction_changed']:,} |",
        f"| Raw up to cleaned down | {sample['raw_up_to_cleaned_down']:,} |",
        f"| Raw down to cleaned up | {sample['raw_down_to_cleaned_up']:,} |",
        "",
        f"S0 matches `E_clean_dir_*` with maximum absolute coefficient difference "
        f"{val['max_abs_diff']:.3e}. Validation passed: {val['passed']}.",
        "",
        "## Key coefficients",
        "",
        "| Spec | Outcome | Term | Estimate | t | p |",
        "|---|---|---|---:|---:|---:|",
    ]
    for _, r in key.iterrows():
        lines.append(
            f"| {r.spec} | {r.outcome} | {r.term} | {fnum(r.estimate)} | {float(r.t):.2f} | {float(r.p):.4f} |"
        )
    audit = json.loads((MODULE / "output/regressors/regressor_audit.json").read_text())
    support = pd.read_csv(RES / "symmetry_support.csv")
    xplus = support[(support.k == 1.96) & (support.column == "Xplus")].iloc[0]
    lines += [
        "",
        f"Positive-side excess at k=1.96: {int(audit['Xplus_gt0_rows'])} rows, "
        f"{int(xplus.dates)} dates, top-five dates hold {float(xplus.top5_date_share):.1%} of the excess mass. "
        "That side was pre-specified as descriptive.",
        "",
        "## Primary kink tests",
        "",
        "Negative side. `neg_no_kink` is the test of a single straight line.",
        "",
        "| Spec | Outcome | Test | p |",
        "|---|---|---|---:|",
    ]
    primary = tests[tests.primary.astype(bool)]
    for _, r in primary.iterrows():
        lines.append(f"| {r.spec} | {r.outcome} | {r.test} | {float(r.p):.4f} |")

    lines += [
        "",
        "## S4 negative-side equality",
        "",
        "| Outcome | Test | p |",
        "|---|---|---:|",
    ]
    keep = s4[s4.test.isin(["within_equal", "extra_equal", "joint_equal", "total_equal"])]
    for _, r in keep.iterrows():
        lines.append(f"| {r.outcome} | {r.test} | {float(r.p):.4f} |")

    lines += [
        "",
        "## Band sensitivity, negative-side extra slope",
        "",
        "| k | Outcome | Extra slope | t | Extra-slope p | Kink p | Rows beyond band |",
        "|---:|---|---:|---:|---:|---:|---:|",
    ]
    for _, r in band.sort_values(["multiplier", "outcome"]).iterrows():
        lines.append(
            f"| {float(r.multiplier):.2f} | {r.outcome} | {fnum(r.beta2_neg)} | {float(r.t2_neg):.2f} | "
            f"{float(r.p2_neg):.4f} | {float(r.eq_p_neg):.4f} | {int(r.outside_neg_rows):,} |"
        )

    lines += [
        "",
        "## Within-band symmetry at k = 1.96",
        "",
        "| Outcome | diff | se | p | Holm p |",
        "|---|---:|---:|---:|---:|",
    ]
    within = sym[sym.test == "sym_within"]
    for _, r in within.iterrows():
        lines.append(
            f"| {r.outcome} | {fnum(r['diff'])} | {fnum(r.se)} | {float(r.p):.4f} | {float(r.p_holm):.4f} |"
        )
    lines += [
        "",
        "## Reading boundary",
        "",
        "A threshold claim needs a within-band slope near zero, a positive extra slope, "
        "and rejection of equal within and extra slopes. S0 is the linear cleaned benchmark. "
        "The consensus weight is fixed, so these standard errors do not include first-stage uncertainty. "
        "The associations are descriptive.",
        "",
    ]
    (MODULE / "RESULTS.md").write_text("\n".join(lines))
    print(f"wrote {MODULE / 'RESULTS.md'}")


if __name__ == "__main__":
    main()
