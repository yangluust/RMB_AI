#!/usr/bin/env python3
"""Write the two S3 tables and compare them with the saved project results."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import PUBLISHED, RESULT  # noqa: E402

RAW_PUBLISHED = PUBLISHED / "Baseline Regression M2 L-spline C-kink (Extensive)" / "output" / "results"
CLEAN_PUBLISHED = PUBLISHED / "Baseline Regression M2 L-spline C-kink (Extensive+Pooled C)" / "output" / "results"


def signed(value: float, digits: int) -> str:
    text = f"{abs(value):.{digits}f}"
    return f"\u2212{text}" if value < 0 else text


def cell(estimate: float, tstat: float) -> str:
    return f"{signed(estimate, 6)} ({signed(tstat, 2)})"


def format_p(pvalue: float) -> str:
    if 0.05 <= pvalue < 0.06:
        return f"{pvalue:.4f}"
    return f"{pvalue:.3f}"


def table(spec_rows: list[dict], kink: dict[str, float], *, emphasize_du: bool) -> str:
    lines = [
        "| Spec | outcome | $W^-$ (within) | $X^-$ (extra beyond) | Two-sided p |",
        "|---|---|---:|---:|---:|",
    ]
    for row in spec_rows:
        within = cell(row["w"], row["wt"])
        beyond = cell(row["x"], row["xt"])
        pvalue = format_p(row["p"])
        if emphasize_du and row["label"] == "Du":
            beyond = f"**{beyond}**"
            pvalue = f"**{pvalue}**"
        lines.append(f"| S3 | {row['label']} | {within} | {beyond} | {pvalue} |")
    lines.append("")
    lines.append(
        "Kink test: S3 Du p="
        f"{kink['du']:.3f}; S3 Dminus p={kink['dminus']:.3f}."
    )
    return "\n".join(lines)


def rows_from(payload: dict, mapping: list[tuple[str, str]]) -> list[dict]:
    out = []
    for outcome, label in mapping:
        result = payload["results"][outcome]
        out.append({
            "label": label,
            "w": result["params"]["Wminus"],
            "wt": result["tvalues"]["Wminus"],
            "x": result["params"]["Xminus"],
            "xt": result["tvalues"]["Xminus"],
            "p": result["pvalues"]["Xminus"],
        })
    return out


def compare(payload: dict, published_results: dict, published_tests: pd.DataFrame, outcomes: list[str], spec: str) -> list[str]:
    failures = []
    saved = published_results["results"]
    for outcome in outcomes:
        for term in ["Wminus", "Xminus"]:
            got = payload["results"][outcome]["params"][term]
            target = float(saved[outcome]["params"][term])
            if not np.isclose(got, target, rtol=0, atol=1e-8):
                failures.append(f"{spec} {outcome} {term}: {got} vs {target}")
            got_t = payload["results"][outcome]["tvalues"][term]
            target_t = float(saved[outcome]["tvalues"][term])
            if not np.isclose(got_t, target_t, rtol=0, atol=1e-6):
                failures.append(f"{spec} {outcome} {term} t: {got_t} vs {target_t}")
        got_p = payload["kink_tests"][outcome]["no_kink"]["p"]
        target_p = float(
            published_tests.loc[
                (published_tests["spec"] == "S3_both")
                & (published_tests["outcome"] == outcome)
                & (published_tests["test"] == "neg_no_kink"),
                "p",
            ].iloc[0]
        )
        if not np.isclose(got_p, target_p, rtol=0, atol=1e-6):
            failures.append(f"{spec} {outcome} kink p: {got_p} vs {target_p}")
    if payload["n"] != published_results["sample"]["n"] or payload["dates"] != published_results["sample"]["dates"]:
        failures.append(f"{spec} sample {payload['n']}/{payload['dates']} vs published")
    return failures


def main() -> None:
    raw = json.loads((RESULT / "s3_raw.json").read_text(encoding="utf-8"))
    cleaned = json.loads((RESULT / "s3_cleaned.json").read_text(encoding="utf-8"))
    raw_rows = rows_from(raw, [("Du", "Du"), ("Dd", "Dd"), ("Dminus", "Dminus")])
    clean_rows = rows_from(cleaned, [("Du_clean", "Du"), ("Dd_clean", "Dd"), ("Dminus_clean", "Dminus")])
    raw_table = table(raw_rows, {
        "du": raw["kink_tests"]["Du"]["no_kink"]["p"],
        "dminus": raw["kink_tests"]["Dminus"]["no_kink"]["p"],
    }, emphasize_du=True)
    clean_table = table(clean_rows, {
        "du": cleaned["kink_tests"]["Du_clean"]["no_kink"]["p"],
        "dminus": cleaned["kink_tests"]["Dminus_clean"]["no_kink"]["p"],
    }, emphasize_du=False)
    raw_published = json.loads((RAW_PUBLISHED / "S3_both" / "results.json").read_text(encoding="utf-8"))
    clean_published = json.loads((CLEAN_PUBLISHED / "S3_both" / "results.json").read_text(encoding="utf-8"))
    raw_tests = pd.read_csv(RAW_PUBLISHED / "kink_tests.csv")
    clean_tests = pd.read_csv(CLEAN_PUBLISHED / "kink_tests.csv")
    failures = compare(raw, raw_published, raw_tests, ["Du", "Dd", "Dminus"], "raw")
    failures += compare(cleaned, clean_published, clean_tests, ["Du_clean", "Dd_clean", "Dminus_clean"], "cleaned")
    report = [
        "# Replicated S3 tables",
        "",
        "Main text, raw revision direction. Sample "
        f"{raw['n']:,} rows / {raw['dates']:,} dates.",
        "",
        raw_table,
        "",
        "Appendix, consensus weight 0.4221. Sample "
        f"{cleaned['n']:,} rows / {cleaned['dates']:,} dates.",
        "",
        clean_table,
        "",
        "## Comparison with the saved results",
        "",
    ]
    if failures:
        report.append("Differences larger than the tolerance:")
        report.extend(f"- {item}" for item in failures)
        status = "FAIL"
    else:
        report.append(
            "Wminus and Xminus match the saved JSON within 1e-8, t-statistics within 1e-6, "
            "and the negative-side kink tests within 1e-6. Both samples match."
        )
        status = "PASS"
    text = "\n".join(report) + "\n"
    (RESULT / "s3_tables.md").write_text(text, encoding="utf-8")
    (RESULT / "comparison.json").write_text(json.dumps({"status": status, "failures": failures}, indent=1))
    print(status)
    if failures:
        print("\n".join(failures))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
