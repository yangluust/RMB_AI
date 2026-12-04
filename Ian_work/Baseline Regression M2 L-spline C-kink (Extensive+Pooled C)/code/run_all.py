#!/usr/bin/env python3
"""Run the cleaned-direction C-kink flow in order. Stop at the first failure."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1]
PY = sys.executable
STEPS = [
    MODULE / "code/build_regressors.py",
    MODULE / "code/run_models.py",
    MODULE / "code/run_s4_l_invariance.py",
    MODULE / "code/run_symmetry_tests.py",
    MODULE / "robustness check/code/run_band_sensitivity.py",
    MODULE / "robustness check/code/run_binned_profile.py",
    MODULE / "code/make_figures.py",
    MODULE / "code/make_s4_figure.py",
    MODULE / "robustness check/code/make_figures.py",
    MODULE / "code/write_results.py",
]


def main() -> None:
    for step in STEPS:
        print(f"\n=== {step.relative_to(MODULE)} ===", flush=True)
        completed = subprocess.run([PY, str(step)], check=False)
        if completed.returncode != 0:
            raise SystemExit(f"{step.name} failed with status {completed.returncode}")
    print("\ncompleted", flush=True)


if __name__ == "__main__":
    main()
