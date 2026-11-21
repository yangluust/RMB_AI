#!/usr/bin/env python3
"""Golden-value check for the CNY/USD fixing-forecast snapshot.

    python3 scripts/check_golden_values.py --write   # regenerate docs/golden_values.csv
    python3 scripts/check_golden_values.py           # verify current tree

Two kinds of row:

  json       a scalar reached by a dotted path inside a results.json
  csv_rows   the row count of a generated panel

Rows whose ``requires_rebuild`` flag is 1 live in artefacts that are not
shipped; when the artefact is absent the check reports SKIP instead of failing.
Tolerance is absolute and defaults to 0 (exact) for row counts and integers.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "docs" / "golden_values.csv"

# Artefacts produced by scripts/rebuild_all.sh, with their stable row counts.
CHAIN = [
    ("fe_panel", "Fixed Effects: institution, quarter and horizon/output/behavior_fe_panel_h252.csv.gz", 314633),
    ("cleaned_fact", "cleaned/data/forecast_observation_fact_h252.csv.gz", 314633),
    ("audited_panel", "Two-Part Process Validation/Step 1 Zero Nonzero Revision Distribution/output/audited_distribution_panel.csv.gz", 314633),
    ("cumulative_net", "(preset)Cumulative Fixing Deviation between two adjustments/Cumulative FD Variants/output/net/cumulative_fd_panel.csv.gz", 314633),
]

# Results files that ship in the repository.
RESULT_GLOBS = [
    "Baseline Regression 21d rolling/output/results.json",
    "Baseline Regression cleaned M2 (pooled c)/output/results.json",
    "Baseline Regression extensive margin/M1 Cumulative Z/output/results.json",
    "Baseline Regression extensive margin/M2 Cumulative Z plus L/output/results.json",
    "Baseline Regression extensive margin/M3 Daily Z plus L/output/results.json",
    "Baseline Regression extensive margin/M4 L only/output/results.json",
    "Baseline Regression intensive margin/Absolute Revision Size/output/results.json",
    "Baseline Regression intensive margin/Signed Revision/output/results.json",
    "A-T replication/output/at_extensive/results.json",
]

SAMPLE_KEYS = ["sample.rows", "sample.revisions"]


def dig(obj, dotted):
    cur = obj
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def json_rows():
    """(group, relpath, key, expected) for every scalar we pin."""
    out = []
    for rel in RESULT_GLOBS:
        path = ROOT / rel
        if not path.is_file():
            continue
        data = json.loads(path.read_text())
        group = rel.split("/")[0] if "/" in rel else rel
        for key in SAMPLE_KEYS:
            value = dig(data, key)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                out.append((group, rel, key, value))
        models = data.get("models")
        if not isinstance(models, dict) or not models:
            continue
        first = next(iter(models))
        for name, model in models.items():
            n = model.get("n") if isinstance(model, dict) else None
            if isinstance(n, int):
                out.append((group, rel, f"models.{name}.n", n))
        prior = dig(models.get(first), "params.prior_log")
        if isinstance(prior, (int, float)):
            out.append((group, rel, f"models.{first}.params.prior_log", prior))
    return out


def write_golden():
    rows = []
    for name, rel, expected in CHAIN:
        rows.append(dict(group=name, source=rel, kind="csv_rows", key="",
                         expected=expected, atol=0, requires_rebuild=1))
    for group, rel, key, expected in json_rows():
        tol = 0 if isinstance(expected, int) else 1e-9
        rows.append(dict(group=group, source=rel, kind="json", key=key,
                         expected=repr(expected), atol=tol, requires_rebuild=0))
    GOLDEN.parent.mkdir(exist_ok=True)
    with GOLDEN.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["group", "source", "kind", "key",
                                                "expected", "atol", "requires_rebuild"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {GOLDEN.relative_to(ROOT)} with {len(rows)} rows")
    for r in rows:
        print(f"  {r['kind']:<9} {r['key'] or '(rows)':<42} {r['source'][-58:]}")


def count_rows(path):
    """Row count of a CSV/CSV.GZ without loading it into memory."""
    import pandas as pd
    return len(pd.read_csv(path, usecols=[0], low_memory=False))


def verify():
    if not GOLDEN.is_file():
        sys.exit(f"missing {GOLDEN.relative_to(ROOT)}; run --write first")
    checked = skipped = 0
    failures = []
    for row in csv.DictReader(GOLDEN.open(encoding="utf-8")):
        rel = row["source"]
        path = ROOT / rel
        absence_is_ok = row["requires_rebuild"] == "1"
        if not path.is_file():
            if absence_is_ok:
                skipped += 1
                continue
            failures.append((rel, row["key"], "file missing"))
            continue
        if row["kind"] == "csv_rows":
            actual = count_rows(path)
        else:
            actual = dig(json.loads(path.read_text()), row["key"])
            if actual is None:
                failures.append((rel, row["key"], "key not found"))
                continue
        expected = float(row["expected"])
        if abs(float(actual) - expected) > float(row["atol"]):
            failures.append((rel, row["key"], f"expected {expected!r}, got {actual!r}"))
        else:
            checked += 1

    print(f"golden values: {checked} matched, {skipped} skipped (artefact absent), {len(failures)} failed")
    for rel, key, why in failures:
        print(f"  FAIL {rel} :: {key or '(rows)'} :: {why}")
    return 1 if failures else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate docs/golden_values.csv")
    args = parser.parse_args()
    if args.write:
        write_golden()
    else:
        raise SystemExit(verify())
