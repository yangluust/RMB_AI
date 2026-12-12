#!/usr/bin/env python3
"""Validate the FD repair against immutable sources and its pre-repair snapshot."""
from __future__ import annotations

import csv
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import sys

import numpy as np
import pandas as pd

from run_strict_pipeline import digest


ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent
ARCHIVE = ROOT / "archive/pooled_regime_windows"
OUTPUT = ROOT / "output/current_validation"
DAILY_NAME = "data/market_residual_fixing_deviation_regime_selected_30d.csv"
PANEL_NAME = "output/strict_cumulative_fixing_deviation_panel_h252.csv.gz"
Z = "Z_FD_market_residual_strict_tm1_log"


def find_dependencies(value, sources: dict[str, str]) -> dict[str, str]:
    found = {}
    if isinstance(value, dict):
        for path in sources:
            if path in value and isinstance(value[path], str):
                found[path] = value[path]
        if value.get("path") in sources and isinstance(value.get("sha256"), str):
            found[value["path"]] = value["sha256"]
        paths = value.get('input_paths', {})
        hashes = value.get('input_sha256', {})
        if isinstance(paths, dict) and isinstance(hashes, dict):
            for label, path in paths.items():
                if isinstance(path, str) and path in sources and isinstance(hashes.get(label), str):
                    found[path] = hashes[label]
        for nested in value.values():
            found.update(find_dependencies(nested, sources))
    elif isinstance(value, list):
        for nested in value:
            found.update(find_dependencies(nested, sources))
    return found


def dependency_status(*, recorded: str, current: str | None) -> str:
    if current is None:
        return "missing_source"
    return "current" if recorded == current else "historical_input_mismatch"


def collect_dependency_status() -> list[dict]:
    sys.path.insert(0, str(PROJECT / 'report/code'))
    from audit_result_freshness import dependency_rows
    return dependency_rows()


def collect_legacy_dependency_status() -> list[dict]:
    sources = {}
    canonical = {}
    names = [DAILY_NAME, PANEL_NAME, "output/strict_revision_sample_h252.csv.gz",
             "output/in_sample_filled/daily_residuals.csv",
             "output/in_sample_filled/cumulative_fixing_deviation_panel_h252.csv.gz",
             "output/in_sample_filled/revision_sample_h252.csv.gz"]
    for name in names:
        path = ROOT / name
        identity = digest(path) if path.exists() else None
        for alias in [name, str(path), str(path.relative_to(PROJECT))]:
            sources[alias] = identity
            canonical[alias] = str(path)
    folders = [ROOT / "output/zfd_distribution", PROJECT / "Baseline Regression",
               PROJECT / "Two-Part Process Validation", PROJECT / "report/output",
               PROJECT.parent / "lumpy forecast in CNY:USD availability audit/output"]
    files = set()
    for folder in folders:
        files.update(folder.rglob("*metadata.json"))
        files.update(folder.rglob("diagnostics.json"))
    rows = []
    for path in sorted(files):
        if "archive" in path.parts:
            continue
        saved = json.loads(path.read_text())
        found = find_dependencies(saved, sources)
        config = saved.get("effective_config", {})
        if isinstance(config, dict) and config.get("input") in sources and "input_sha256" in saved:
            found[config["input"]] = saved["input_sha256"]
        for source, recorded in found.items():
            rows.append({"metadata_path": str(path), "input_path": canonical[source],
                         "recorded_sha256": recorded, "current_sha256": sources[source],
                         "status": dependency_status(recorded=recorded, current=sources[source])})
    # Both configured profiles must be present, even when no metadata can be read.
    for config_name in ["zfd_distribution.json", "zfd_distribution_in_sample_filled.json"]:
        config = json.loads((ROOT / "config" / config_name).read_text())
        metadata = ROOT / config["output_directory"] / "metadata.json"
        if not metadata.exists():
            rows.append({"metadata_path": str(metadata), "input_path": str(ROOT / config["input"]),
                         "recorded_sha256": None, "current_sha256": sources[config["input"]],
                         "status": "missing_metadata"})
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-directory", type=Path, default=OUTPUT)
    parser.add_argument("--protection-manifest", type=Path,
                        default=PROJECT / "report/output/z_freshness_sync/protection_before.json")
    args = parser.parse_args()
    output = args.output_directory.resolve()
    if output == (ROOT / "output/continuous_regime_repair").resolve():
        raise ValueError("The original repair-stage record is protected; select a separate destination")
    for row in csv.DictReader((ARCHIVE / "SNAPSHOT_MANIFEST.csv").open()):
        assert digest(ARCHIVE / row["path"]) == row["sha256"], "Pre-repair snapshot changed"
    protected = json.loads(args.protection_manifest.read_text())["files"]
    changed_protected = [path for path, value in protected.items() if digest(Path(path)) != value]
    assert not changed_protected, f"Protected files changed: {changed_protected}"

    config = json.loads((ROOT / "config/strict_pipeline.json").read_text())
    old_config = json.loads((ARCHIVE / "config/strict_pipeline.json").read_text())
    for key, value in old_config.items():
        assert config[key] == value, f"Unrelated configuration changed: {key}"
    window = int(config["rolling_window"])
    date_columns = ["fixing_date", "training_first_fixing_date", "training_last_fixing_date"]
    new = pd.read_csv(ROOT / DAILY_NAME, parse_dates=date_columns, float_precision="round_trip")
    old = pd.read_csv(ARCHIVE / DAILY_NAME, parse_dates=["fixing_date"], float_precision="round_trip")

    raw = pd.read_excel(ROOT / "input/new_pillar1724.xlsx").sort_values("Date").reset_index(drop=True)
    raw["Date"] = pd.to_datetime(raw["Date"])
    calendar = pd.read_csv(ROOT / "input/daily_fixing_event_panel_exposure_20bp.csv.gz",
                           usecols=["date"]).drop_duplicates().sort_values("date")
    dates = pd.to_datetime(calendar["date"])
    next_dates = pd.Series(dates.shift(-1).to_numpy(), index=dates)
    raw["realization_date"] = raw["Date"].map(next_dates)
    source_fields = ["S_CP", "close", "StDT", "St+1NT", "Sbart+1"]
    usable = raw["Date"].shift(-1).eq(raw["realization_date"]) & raw[source_fields].notna().all(axis=1)
    previous_end = pd.Timestamp.min
    segment_rows = []
    for segment_id, rule in enumerate(config["regime_rules"], start=1):
        end = pd.Timestamp(rule["end_date"])
        source_dates = raw.loc[usable & raw.realization_date.gt(previous_end)
                               & raw.realization_date.le(end), "realization_date"].reset_index(drop=True)
        observed = new.loc[new.regime_segment_id.eq(segment_id)].sort_values("fixing_date")
        expected_dates = source_dates.iloc[window:].tolist()
        assert observed.fixing_date.tolist() == expected_dates, "Incorrect segment warm-up or output dates"
        for offset, row in enumerate(observed.itertuples(index=False)):
            training = source_dates.iloc[offset:offset + window]
            assert row.training_first_fixing_date == training.iloc[0]
            assert row.training_last_fixing_date == training.iloc[-1]
        old_segment = old.loc[old.fixing_date.gt(previous_end) & old.fixing_date.le(end)]
        segment_rows.append({
            "regime_segment_id": segment_id, "regime": rule["label"],
            "segment_end_fixing_date": rule["end_date"],
            "usable_transitions": len(source_dates), "warmup_transitions": min(window, len(source_dates)),
            "old_daily_residual_rows": len(old_segment), "new_daily_residual_rows": len(observed),
            "removed_daily_residual_rows": len(old_segment) - len(observed),
            "new_first_residual_fixing_date": None if observed.empty else observed.fixing_date.min().date().isoformat(),
        })
        previous_end = end

    shared = old[["fixing_date", "market_residual_fd_log"]].merge(
        new[["fixing_date", "market_residual_fd_log"]], on="fixing_date", validate="one_to_one", suffixes=("_old", "_new"))
    assert len(shared) == len(new), "Repair unexpectedly adds daily residual dates"
    max_shared_difference = float((shared.market_residual_fd_log_old - shared.market_residual_fd_log_new).abs().max())
    assert max_shared_difference < 1e-12, "Residuals outside the repaired warm-up changed"

    keys = ["date", "company", "target_id"]
    panel_columns = keys + ["fixing_day_index", "previous_forecast_reset_fixing_day_index", Z]
    panel = pd.read_csv(ROOT / PANEL_NAME, usecols=panel_columns)
    old_panel = pd.read_csv(ARCHIVE / PANEL_NAME, usecols=keys + [Z])
    comparison = old_panel.merge(panel[keys + [Z]], on=keys, validate="one_to_one", suffixes=("_old", "_new"))
    assert len(comparison) == len(old_panel) == len(panel), "Panel keys or row count changed"
    old_valid, new_valid = comparison[f"{Z}_old"].notna(), comparison[f"{Z}_new"].notna()
    assert not (new_valid & ~old_valid).any(), "Repair unexpectedly restores an incomplete interval"
    np.testing.assert_allclose(comparison.loc[new_valid, f"{Z}_old"],
                               comparison.loc[new_valid, f"{Z}_new"], atol=1e-12, rtol=0.0)

    fixing = panel[["fixing_day_index", "date"]].drop_duplicates().sort_values("fixing_day_index")
    values = pd.to_datetime(fixing.date).map(new.set_index("fixing_date").market_residual_fd_log).to_numpy()
    first_available = int(np.flatnonzero(np.isfinite(values))[0])
    intervals = panel[["fixing_day_index", "previous_forecast_reset_fixing_day_index"]].drop_duplicates()
    expected_values = []
    for current, reset in intervals.itertuples(index=False, name=None):
        if not np.isfinite(reset) or current < first_available:
            expected_values.append(np.nan)
            continue
        interval = values[int(reset) + 1:int(current)]
        expected_values.append(float(interval.sum()) if np.isfinite(interval).all() else np.nan)
    intervals["expected_z"] = expected_values
    independent = panel.merge(intervals, on=["fixing_day_index", "previous_forecast_reset_fixing_day_index"],
                               how="left", validate="many_to_one")
    np.testing.assert_allclose(independent[Z], independent.expected_z, atol=1e-12, rtol=0.0, equal_nan=True)

    statuses = collect_dependency_status()
    stale = [row for row in statuses if row["status"] in {'historical_input_mismatch','stale_current_input','missing_source'}]
    current_stale = [row for row in statuses if row['status'] in {'stale_current_input','missing_source'}]
    assert not current_stale, f'Current dependencies are stale: {current_stale}'
    panel_inputs = {str(ROOT / PANEL_NAME), str(ROOT / 'output/in_sample_filled/cumulative_fixing_deviation_panel_h252.csv.gz')}
    distribution_rows = [row for row in statuses if "output/zfd_distribution" in row["metadata_path"] and row['input_path'] in panel_inputs]
    assert len(distribution_rows) == 2 and all(row["status"] == "current" for row in distribution_rows), "Current distribution inputs are missing or stale"

    record = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "command": f'{sys.executable} "{Path(__file__)}"',
        "code_sha256": digest(Path(__file__)),
        "config_sha256": digest(ROOT / "config/strict_pipeline.json"),
        "inputs": {str(path.relative_to(ROOT)): digest(path) for path in
                   [ROOT / DAILY_NAME, ROOT / PANEL_NAME, ARCHIVE / DAILY_NAME, ARCHIVE / PANEL_NAME,
                    ROOT / "input/new_pillar1724.xlsx", ROOT / "input/daily_fixing_event_panel_exposure_20bp.csv.gz"]},
        "runtime": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__},
        "old_daily_residual_rows": len(old), "new_daily_residual_rows": len(new),
        "removed_daily_residual_rows": len(old) - len(new),
        "max_shared_daily_residual_difference_log": max_shared_difference,
        "panel_rows": len(panel), "old_strict_z_available_rows": int(old_valid.sum()),
        "new_strict_z_available_rows": int(new_valid.sum()),
        "lost_strict_z_available_rows": int((old_valid & ~new_valid).sum()),
        "unique_intervals_directly_checked": len(intervals),
        "protected_files_checked": len(protected), "protected_files_unchanged": True,
        "stale_dependency_records": len(stale),
        "stale_current_dependency_records": len(current_stale),
        "historical_dependency_records": sum(row['status']=='historical_input_mismatch' for row in statuses),
        "fd_independent_projection_records": sum(row['status']=='fd_independent_projection_verified' for row in statuses),
        "validation": {"snapshot_hashes": True, "unchanged_regime_rules": True,
                       "independent_segment_date_windows": True, "unaffected_daily_residuals": True,
                       "panel_key_preservation": True, "direct_interval_sum": True,
                       "protected_files_unchanged": True},
        "scope": "Validation of stored strict FD and live dependencies only; no FD or downstream estimators rerun.",
        "historical_repair_record": "output/continuous_regime_repair/validation_record.json",
        "dependency_status_semantics": "historical_input_mismatch describes a retained file, not the absence of a newer version",
        "in_sample_filled_present": (ROOT / "output/in_sample_filled/diagnostics.json").exists(),
        "current_distribution_versions": ["with_gaps", "in_sample_filled"],
    }
    output.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(segment_rows).to_csv(output / "segment_comparison.csv", index=False)
    pd.DataFrame(statuses).to_csv(output / "dependency_status.csv", index=False)
    (output / "validation_record.json").write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps({key: record[key] for key in ["old_daily_residual_rows", "new_daily_residual_rows",
          "removed_daily_residual_rows", "old_strict_z_available_rows", "new_strict_z_available_rows",
          "unique_intervals_directly_checked", "protected_files_checked", "stale_dependency_records"]}, indent=2))


if __name__ == "__main__":
    main()
