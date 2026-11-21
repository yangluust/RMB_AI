#!/usr/bin/env python3
"""Read-only artifact and independent inference checks for both baseline FD runs."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t

from run_fd_version_reruns import BASE, PROJECT, BASELINE, check_protection, require
import sys
sys.path.insert(0, str(PROJECT / 'report/code'))
from artifact_identity import execution_source, current_path


def main() -> None:
    summary = BASE / "output/fd_version_reruns"
    record = json.loads((summary / "run_record.json").read_text())
    require(record["status"] == "completed" and record["completed_analyses"] == 10, "Rerun incomplete")
    require(record["two_part_rerun"] is False, "Two-Part unexpectedly in scope")
    execution_source(BASE / "code/run_fd_version_reruns.py", record["driver_code_sha256"])
    for name, expected in record["source_hashes"].items():
        execution_source(PROJECT / name, expected)
    protected = check_protection(path=summary / "protection_before.json")
    max_p_difference = 0.0
    max_critical_difference = 0.0
    for rel in record["outputs"]:
        output = PROJECT / rel
        diag = json.loads((output / "diagnostics.json").read_text())
        for category in ["input_hashes", "config_hashes", "code_hashes"]:
            for name, expected in diag[category].items():
                execution_source(PROJECT / name, expected)
        for artifact in [output / "SOURCE_MANIFEST.csv", summary / "SOURCE_MANIFEST.csv"]:
            with artifact.open(newline="") as handle:
                for row in csv.DictReader(handle):
                    target = PROJECT / row["path"]
                    if (target.suffix == '.json' and 'config' in target.parts) or (target.suffix == '.py' and 'code' in target.parts) or target.suffix == '.md':
                        execution_source(target, row["sha256"])
                    else:
                        require(BASELINE.digest(current_path(target)) == row["sha256"], f"Saved output changed: {row['path']}")
        coef = pd.read_csv(output / "coefficients.csv")
        sample = pd.read_csv(output / "complete_case_sample.csv.gz", parse_dates=["date"])
        require(len(sample) == diag["observations"] and not sample.duplicated(["date", "company", "target_id"]).any(), "Sample mismatch")
        require(not sample.isna().any().any(), "Complete-case output has missing values")
        require(diag["fd_version"] == output.name, "Version label and output path differ")
        fd = pd.read_csv(current_path(PROJECT / diag["effective_config"]["input_z_panel"]),
                         usecols=["date", "company", "target_id", diag["effective_config"]["z_column_bp"]], parse_dates=["date"])
        matched = sample.merge(fd, on=["date", "company", "target_id"], how="left", validate="one_to_one")
        source_z = matched[diag["effective_config"]["z_column_bp"]].to_numpy(float) / diag["effective_config"]["scales"]["bp_per_100bp_unit"]
        sample_z = "z_100bp_signed" if diag["model"] == "signed_revision" else "z_100bp_abs"
        expected_z = source_z if diag["model"] == "signed_revision" else np.abs(source_z)
        np.testing.assert_allclose(matched[sample_z], expected_z, atol=1e-12, rtol=1e-9)
        require(diag["fixed_effects"] == ["company", "decision_quarter", "horizon_month_21d"] and diag["cluster"] == "date", "Specification changed")
        df = diag["reference_degrees_of_freedom"]
        expected_p = 2 * t.sf(np.abs(coef.estimate / coef.clustered_standard_error), df=df)
        np.testing.assert_allclose(coef.p_value, expected_p, atol=1e-12, rtol=1e-8)
        critical = float(t.ppf(0.975, df=df))
        np.testing.assert_allclose(diag["critical_value_95"], critical, atol=1e-10, rtol=1e-10)
        max_p_difference = max(max_p_difference, float(np.max(np.abs(coef.p_value - expected_p))))
        max_critical_difference = max(max_critical_difference, abs(diag["critical_value_95"] - critical))
        np.testing.assert_allclose(coef.ci95_lower, coef.estimate - critical * coef.clustered_standard_error, atol=1e-10, rtol=1e-9)
        np.testing.assert_allclose(coef.ci95_upper, coef.estimate + critical * coef.clustered_standard_error, atol=1e-10, rtol=1e-9)
        if (output / "marginal_effects.csv").exists():
            effects = pd.read_csv(output / "marginal_effects.csv")
            covariance = pd.read_csv(output / "clustered_covariance.csv", index_col=0)
            np.testing.assert_allclose(covariance.to_numpy(), covariance.to_numpy().T, atol=1e-12, rtol=1e-9)
            np.testing.assert_allclose(np.sqrt(np.diag(covariance)), coef.clustered_standard_error, atol=1e-12, rtol=1e-9)
            if diag["model"] == "revision_probability":
                terms = ["z_100bp_abs", "z_abs_x_volatility"]
                x, outcome = "volatility_z", "marginal_effect_per_100bp_abs_Z"
                quantile_source = sample[["date", "volatility_z"]].drop_duplicates("date").volatility_z
            else:
                terms = ["volatility_z", "z_signed_x_volatility"]
                x, outcome = "z_100bp_signed", "marginal_effect_bp_per_1sd_volatility"
                quantile_source = sample.z_100bp_signed
            beta = coef.set_index("term").loc[terms, "estimate"].to_numpy()
            variance = covariance.loc[terms, terms].to_numpy()
            for row in effects.to_dict("records"):
                q = row["quantile_probability"]
                expected_x = float(quantile_source.quantile(q, interpolation="linear"))
                np.testing.assert_allclose(row[x], expected_x, atol=1e-12, rtol=1e-9)
                expected_effect = beta[0] + beta[1] * expected_x
                expected_se = np.sqrt(variance[0, 0] + 2 * expected_x * variance[0, 1] + expected_x ** 2 * variance[1, 1])
                np.testing.assert_allclose([row[outcome], row["standard_error"], row["ci95_lower"], row["ci95_upper"]],
                                           [expected_effect, expected_se, expected_effect - critical * expected_se, expected_effect + critical * expected_se],
                                           atol=1e-10, rtol=1e-9)
    comparison = pd.read_csv(summary / "sample_comparison.csv")
    require(not comparison.duplicated(["fd_version", "analysis"]).any() and len(comparison) == 10, "Summary identity invalid")
    coefficients = pd.read_csv(summary / "coefficient_comparison.csv")
    require(not coefficients.duplicated(["fd_version", "analysis", "term"]).any(), "Coefficient comparison key invalid")
    print(json.dumps({"status": "passed", "analyses_verified": 10, "protected_execution_snapshots_verified": protected,
                      "independent_scipy_inference": True, "marginal_effect_formulas_and_quantiles_checked": True,
                      "actual_sample_fd_join_checked": True, "max_p_value_difference": max_p_difference,
                      "max_t_critical_difference": max_critical_difference, "two_part_rerun": False}, indent=2))


if __name__ == "__main__":
    main()
