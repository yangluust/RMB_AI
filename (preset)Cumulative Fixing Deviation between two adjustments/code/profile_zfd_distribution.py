"""Describe current signed cumulative Z; do not rebuild inputs or set bins."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize_distribution(*, data: pd.DataFrame, config: dict) -> list[dict]:
    zcol, logcol = config["variable_bp"], config["variable_log"]
    keys = ["date", "company", "target_id"]
    columns = keys + ["risk_set_observed", "horizon_fixing_days", "revision_event",
                      "Z_FD_market_residual_interval_complete_tm1", zcol, logcol]
    if data.duplicated(keys).any():
        raise ValueError("Institution-target-date keys are not unique")
    if not np.allclose(data[zcol], 10000 * data[logcol], equal_nan=True):
        raise ValueError("bp/log unit identity failed")
    if not data[zcol].notna().equals(data["Z_FD_market_residual_interval_complete_tm1"].eq(1)):
        raise ValueError("Strict completeness and exposure availability disagree")
    mask = (data["date"].between(config["date_start"], config["date_end"])
            & data["risk_set_observed"].eq(config["risk_set_observed"])
            & data["horizon_fixing_days"].between(config["horizon_min"], config["horizon_max"]))
    summaries = []
    for name, selected in [("full_risk_set", mask),
                            ("revision_events_only", mask & data["revision_event"].eq(1))]:
        sample = data.loc[selected]
        valid = sample.loc[sample[zcol].notna()]
        values = valid[zcol]
        if len(values) < 2 or not np.isfinite(values).all():
            raise ValueError(f"Invalid exposure support in {name}")
        sd = float(values.std(ddof=config["standard_deviation_ddof"]))
        independent_sd = float(np.sqrt(np.sum((values.to_numpy() - values.mean()) ** 2)
                                       / (len(values) - config["standard_deviation_ddof"])))
        if not np.isclose(sd, independent_sd, rtol=1e-12):
            raise ValueError("Independent standard-deviation calculation failed")
        summaries.append({
            "sample": name, "candidate_rows": int(len(sample)), "valid_rows": int(len(valid)),
            "missing_rows": int(len(sample) - len(valid)), "sd_signed_z_bp": sd,
            "sd_absolute_z_bp": float(values.abs().std(ddof=config["standard_deviation_ddof"])),
            "mean_signed_z_bp": float(values.mean()), "valid_zero_rows": int(values.eq(0).sum()),
            "first_valid_date": valid["date"].min().date().isoformat(),
            "last_valid_date": valid["date"].max().date().isoformat(),
            "comparison_threshold_in_sd_units": float(config["comparison_threshold_bp"] / sd),
            "share_abs_z_below_comparison_threshold": float(values.abs().lt(config["comparison_threshold_bp"]).mean()),
        })
    return summaries


def run_profile(*, config_path: Path) -> dict:
    config_path = config_path.resolve()
    config = json.loads(config_path.read_text())
    source = ROOT / config["input"]
    source_hash = digest(source)
    columns = ["date", "company", "target_id", "risk_set_observed", "horizon_fixing_days",
               "revision_event", "Z_FD_market_residual_interval_complete_tm1",
               config["variable_bp"], config["variable_log"]]
    data = pd.read_csv(source, usecols=columns, parse_dates=["date"], float_precision="round_trip")
    summaries = summarize_distribution(data=data, config=config)
    if source_hash != digest(source):
        raise ValueError("Distribution input changed while reading")
    output = ROOT / config["output_directory"]
    output.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(summaries).to_csv(output / "summary.csv", index=False)
    metadata = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "definition_source": "docs/build_cumulative_fixing_deviation.md",
        "effective_config": config, "input_sha256": source_hash,
        "fd_version": config["fd_version"], "fd_version_label": config["fd_version_label"],
        "config_path": str(config_path.relative_to(ROOT)),
        "command": f'{sys.executable} "{Path(__file__)}" --config "{config_path}"',
        "csv_float_precision": "round_trip",
        "definition_sha256": digest(ROOT / "docs/build_cumulative_fixing_deviation.md"),
        "output_hashes": {"summary.csv": digest(output / "summary.csv")},
        "config_sha256": digest(config_path), "code_sha256": digest(Path(__file__)),
        "environment": {"python": platform.python_version(), "executable": sys.executable,
                        "pandas": pd.__version__, "numpy": np.__version__,
                        "dependency_lock": None},
        "validation": {"unique_keys": True, "bp_equals_10000_log": True,
                       "availability_equals_strict_completeness": True,
                       "independent_sd_check": True},
        "limitations": ["Descriptive exposure sample, not a finalized regression complete-case sample.",
                        "Risk-set dates have unequal numbers of institution-target rows.",
                        "No FE residualization, missing-value imputation, or bin changes.",
                        "Configured 2016 start precedes the first available exposure."],
        "summaries": summaries,
    }
    (output / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "config/zfd_distribution.json")
    args = parser.parse_args()
    metadata = run_profile(config_path=args.config)
    print(json.dumps({"fd_version": metadata["fd_version"], "summaries": metadata["summaries"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
