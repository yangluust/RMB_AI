#!/usr/bin/env python3
"""Build the quarter-time FE behavior panel from the immutable event panel.

The build order is intentional: construct the observation-quarter time label
first, then construct institution and horizon FE identifiers. Target FE is not
constructed. The output is an analysis view and does not replace the input.
"""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys

import numpy as np
import pandas as pd


FE_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = FE_ROOT.parent
PRESET_ROOT = PROJECT_ROOT / "(preset)Cumulative Fixing Deviation between two adjustments"
CONFIG = FE_ROOT / "config" / "behavior_fe.json"
INPUT_PANEL = PRESET_ROOT / "input" / "daily_fixing_event_panel_exposure_20bp.csv.gz"
OUTPUT_PANEL = FE_ROOT / "output" / "behavior_fe_panel_h252.csv.gz"
OUTPUT_LEVELS = FE_ROOT / "output" / "behavior_fe_level_support_h252.csv"
OUTPUT_DIAGNOSTICS = FE_ROOT / "output" / "behavior_fe_diagnostics_h252.json"
MANIFEST = FE_ROOT / "SOURCE_MANIFEST.csv"


def digest(path: Path) -> str:
    checksum = sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            checksum.update(block)
    return checksum.hexdigest()


def load_config() -> dict[str, object]:
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    if config["time_fe"]["frequency"] != "calendar_quarter":
        raise ValueError("This builder only implements calendar-quarter time FE")
    if config["fixed_effects"]["target"] is not None:
        raise ValueError("Target FE must remain disabled for this specification")
    for key in ("main", "robustness"):
        days = int(config["horizon_fe"][key]["fixing_days_per_bin"])
        if days <= 0:
            raise ValueError(f"Invalid horizon bin width for {key}: {days}")
    return config


def add_time_fe(panel: pd.DataFrame, config: dict[str, object]) -> pd.DataFrame:
    """Add time FE labels from the current observation date only."""
    source = str(config["time_fe"]["source_column"])
    if source not in panel:
        raise ValueError(f"Missing time FE source column: {source}")
    panel[source] = pd.to_datetime(panel[source], errors="raise")
    if panel[source].isna().any():
        raise ValueError("Time FE source date contains missing values")
    panel["decision_year"] = panel[source].dt.year.astype("int16")
    panel["decision_quarter"] = panel[source].dt.to_period("Q").astype(str)
    if panel["decision_quarter"].isna().any():
        raise ValueError("Failed to construct decision quarter")
    return panel


def add_fe_ids(panel: pd.DataFrame, config: dict[str, object]) -> tuple[pd.DataFrame, dict[str, list[str]]]:
    """Add deterministic integer IDs after time FE construction."""
    panel["horizon_fixing_days"] = pd.to_numeric(panel["horizon_fixing_days"], errors="raise")
    if panel["horizon_fixing_days"].isna().any() or (panel["horizon_fixing_days"] <= 0).any():
        raise ValueError("Analysis panel contains missing or non-positive horizon values")
    if not np.allclose(panel["horizon_fixing_days"], np.round(panel["horizon_fixing_days"])):
        raise ValueError("horizon_fixing_days must be integer fixing-day counts")

    main_name = str(config["horizon_fe"]["main"]["output_column"])
    main_days = int(config["horizon_fe"]["main"]["fixing_days_per_bin"])
    robustness_name = str(config["horizon_fe"]["robustness"]["output_column"])
    robustness_days = int(config["horizon_fe"]["robustness"]["fixing_days_per_bin"])
    panel[main_name] = np.ceil(panel["horizon_fixing_days"] / main_days).astype("int16")
    panel[robustness_name] = np.ceil(panel["horizon_fixing_days"] / robustness_days).astype("int16")

    level_columns = {
        "institution": ("company", "institution_fe_id"),
        "time": ("decision_quarter", "time_fe_quarter_id"),
        "horizon_main": (main_name, "horizon_month_21d_fe_id"),
        "horizon_robustness": (robustness_name, "horizon_week_5d_fe_id"),
    }
    levels: dict[str, list[str]] = {}
    for level_name, (column, id_column) in level_columns.items():
        if panel[column].isna().any():
            raise ValueError(f"FE column contains missing values: {column}")
        values = sorted(panel[column].astype(str).unique())
        mapping = {value: index for index, value in enumerate(values)}
        panel[id_column] = panel[column].astype(str).map(mapping).astype("int32")
        levels[level_name] = values
    return panel, levels


def support_rows(panel: pd.DataFrame) -> pd.DataFrame:
    specs = [
        ("institution", ["company"]),
        ("time", ["decision_quarter"]),
        ("horizon_main", ["horizon_month_21d"]),
        ("horizon_robustness", ["horizon_week_5d"]),
        ("institution_x_time", ["company", "decision_quarter"]),
        ("time_x_horizon_main", ["decision_quarter", "horizon_month_21d"]),
    ]
    rows: list[dict[str, object]] = []
    for name, columns in specs:
        grouped = panel.groupby(columns, dropna=False, observed=True)
        summary = grouped.agg(
            observations=("date", "size"),
            institutions=("company", "nunique"),
            targets=("target_id", "nunique"),
            revision_events=("revision_event", "sum"),
        ).reset_index()
        for row in summary.to_dict("records"):
            rows.append({"support_group": name, **row})
    return pd.DataFrame(rows)


def support_summary(level_support: pd.DataFrame) -> dict[str, dict[str, float | int]]:
    summary: dict[str, dict[str, float | int]] = {}
    for group, values in level_support.groupby("support_group", observed=True):
        observations = values["observations"]
        summary[str(group)] = {
            "cells": int(len(observations)),
            "min_observations": int(observations.min()),
            "median_observations": float(observations.median()),
            "max_observations": int(observations.max()),
            "cells_le_5_observations": int((observations <= 5).sum()),
        }
    return summary


def update_manifest(paths: list[tuple[Path, str]]) -> None:
    if MANIFEST.exists():
        manifest = pd.read_csv(MANIFEST)
    else:
        manifest = pd.DataFrame(columns=["path", "sha256", "role"])
    for path, role in paths:
        relative = str(path.relative_to(PROJECT_ROOT))
        manifest = manifest.loc[manifest["path"].ne(relative)].reset_index(drop=True)
        manifest = pd.concat(
            [
                manifest,
                pd.DataFrame([{"path": relative, "sha256": digest(path), "role": role}]),
            ],
            ignore_index=True,
        )
    manifest.sort_values("path").to_csv(MANIFEST, index=False)


def main() -> None:
    config = load_config()
    panel = pd.read_csv(INPUT_PANEL, compression="gzip", low_memory=False)
    required = ["date", "company", "target_id", "horizon_fixing_days", "numerical_revision_today", "risk_set_observed"]
    missing = sorted(set(required) - set(panel.columns))
    if missing:
        raise ValueError(f"Input panel missing required columns: {missing}")

    input_rows = len(panel)
    panel["risk_set_observed"] = panel["risk_set_observed"].astype(bool)
    panel["numerical_revision_today"] = panel["numerical_revision_today"].astype(bool)
    panel["revision_event"] = panel["numerical_revision_today"].astype("int8")
    panel["date"] = pd.to_datetime(panel["date"], errors="raise")
    panel["horizon_fixing_days"] = pd.to_numeric(panel["horizon_fixing_days"], errors="coerce")
    max_horizon = int(config["sample"]["max_horizon_fixing_days"])
    keep = panel["horizon_fixing_days"].le(max_horizon)
    if bool(config["sample"]["require_risk_set_observed"]):
        keep &= panel["risk_set_observed"]
    panel = panel.loc[keep].copy()
    if panel.empty:
        raise ValueError("Analysis sample is empty after sample restrictions")
    key = ["date", "company", "target_id"]
    if panel.duplicated(key).any():
        raise ValueError(f"Input panel key is not unique: {key}")

    # Stage 1: current observation date -> calendar-quarter time FE.
    panel = add_time_fe(panel, config)
    # Stage 2: institution and horizon FE, with week horizon as robustness.
    panel, levels = add_fe_ids(panel, config)

    target_year = pd.to_numeric(panel.get("target_year"), errors="coerce")
    mismatch_count = (
        int((target_year.notna() & panel["decision_year"].ne(target_year)).sum())
        if "target_year" in panel
        else None
    )
    level_support = support_rows(panel)
    OUTPUT_PANEL.parent.mkdir(parents=True, exist_ok=True)
    panel.to_csv(OUTPUT_PANEL, index=False, compression="gzip", date_format="%Y-%m-%d")
    level_support.to_csv(OUTPUT_LEVELS, index=False)

    diagnostics = {
        "spec_id": config["spec_id"],
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "command": "python3 code/build_behavior_fe_panel.py",
        "python_version": sys.version,
        "platform": platform.platform(),
        "input": {"path": str(INPUT_PANEL.relative_to(PROJECT_ROOT)), "sha256": digest(INPUT_PANEL), "rows": input_rows},
        "output": {"panel": str(OUTPUT_PANEL.relative_to(PROJECT_ROOT)), "levels": str(OUTPUT_LEVELS.relative_to(PROJECT_ROOT))},
        "sample": {
            "max_horizon_fixing_days": max_horizon,
            "require_risk_set_observed": bool(config["sample"]["require_risk_set_observed"]),
            "rows": int(len(panel)),
            "revision_event_rows": int(panel["revision_event"].sum()),
            "nonrevision_rows": int((panel["revision_event"] == 0).sum()),
            "date_min": panel["date"].min().date().isoformat(),
            "date_max": panel["date"].max().date().isoformat(),
        },
        "time_fe": {
            "source_column": "date",
            "frequency": "calendar_quarter",
            "column": "decision_quarter",
            "levels": levels["time"],
            "level_count": len(levels["time"]),
            "rows_with_decision_year_different_from_target_year": mismatch_count,
            "excluded_sources": config["time_fe"]["exclude_columns"],
        },
        "institution_fe": {"column": "company", "id_column": "institution_fe_id", "level_count": len(levels["institution"])},
        "horizon_fe": {
            "main": {"column": "horizon_month_21d", "id_column": "horizon_month_21d_fe_id", "fixing_days_per_bin": 21, "level_count": len(levels["horizon_main"])},
            "robustness": {"column": "horizon_week_5d", "id_column": "horizon_week_5d_fe_id", "fixing_days_per_bin": 5, "level_count": len(levels["horizon_robustness"])},
        },
        "support": support_summary(level_support),
        "fixed_effects": {"institution": "company", "time": "decision_quarter", "horizon_main": "horizon_month_21d", "horizon_robustness": "horizon_week_5d", "target": None},
        "validation": {
            "key": key,
            "key_unique": True,
            "time_source_is_current_date": True,
            "target_fe_constructed": False,
            "all_horizon_bins_positive": True,
            "source_panel_unchanged": True,
        },
        "code_sha256": digest(Path(__file__)),
    }
    OUTPUT_DIAGNOSTICS.write_text(json.dumps(diagnostics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    update_manifest([
        (FE_ROOT / "README.md", "docs"),
        (FE_ROOT / "docs" / "build_behavior_fe_panel.md", "docs"),
        (CONFIG, "config"),
        (Path(__file__).resolve(), "code"),
        (INPUT_PANEL, "input"),
        (OUTPUT_PANEL, "derived"),
        (OUTPUT_LEVELS, "derived"),
        (OUTPUT_DIAGNOSTICS, "derived"),
    ])
    print(json.dumps(diagnostics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
