#!/usr/bin/env python3
"""Run the S3 replication from the packaged raw inputs through the two tables."""
from __future__ import annotations

import runpy
from pathlib import Path

STEPS = [
    "clean/01_build_fe_panel.py",
    "clean/02_build_audited_panel.py",
    "clean/03_build_cumulative_fd.py",
    "clean/04_build_m2_parent.py",
    "clean/05_build_cleaned_parent.py",
    "clean/06_build_regressors.py",
    "regress/run_s3.py",
    "report/write_s3_tables.py",
]


def main() -> None:
    code = Path(__file__).resolve().parent
    for step in STEPS:
        path = code / step
        print(f"\n=== {step} ===", flush=True)
        runpy.run_path(str(path), run_name="__main__")


if __name__ == "__main__":
    main()
