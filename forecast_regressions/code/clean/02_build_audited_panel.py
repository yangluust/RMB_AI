#!/usr/bin/env python3
"""Audited revision panel: Step 1 prior recovery on the rebuilt FE panel.

The event loader is the recorded load_canonical_events. RAW_DIR is the packaged
Bloomberg folder (114 CSVs), not the path left behind by the Replica move.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import CLEAN, RAW  # noqa: E402

FE_PANEL = CLEAN / "behavior_fe_panel_h252.csv.gz"
BLOOMBERG = RAW / "bloomberg"
OUTPUT = CLEAN / "audited_distribution_panel.csv.gz"
BASELINE = json.loads((RAW / "config" / "baseline_common.json").read_text(encoding="utf-8"))

KEY = ["date", "company", "target_id"]
COLS = KEY + [
    "decision_quarter", "horizon_month_21d", "horizon_fixing_days", "risk_set_observed",
    "forecast_level", "forecast_level_lag1", "forecast_log_lag1", "first_report_on_panel_day",
    "sample_entry_with_preexisting_forecast", "database_events_on_panel_day",
    "same_value_events_on_panel_day", "numerical_events_on_panel_day",
    "any_same_day_timing_ambiguous", "revision_event", "revision_log_panel", "revision_level_panel",
]


def require(flag: bool, message: str) -> None:
    if not bool(flag):
        raise ValueError(message)


def binary(series: pd.Series) -> pd.Series:
    values = series.astype(str).str.lower()
    require(values.isin(["true", "false", "1", "0"]).all(), f"bad binary {series.name}")
    return values.isin(["true", "1"])


PERIOD_QUARTER = re.compile(r"^Q([1-4])-(\d{2})$")
PERIOD_YEAR = re.compile(r"^(\d{4})$")


def period_target(period: str) -> pd.Timestamp:
    text = str(period).strip()
    match = PERIOD_QUARTER.fullmatch(text)
    if match:
        return pd.Period(f"20{match.group(2)}Q{match.group(1)}", freq="Q").end_time.normalize()
    match = PERIOD_YEAR.fullmatch(text)
    if match:
        return pd.Timestamp(year=int(match.group(1)), month=12, day=31)
    return pd.NaT


def load_canonical_events() -> pd.DataFrame:
    paths = sorted(BLOOMBERG.glob("*.csv"))
    if len(paths) != 114:
        raise ValueError(f"Expected 114 institution forecast CSVs, found {len(paths)}")
    frames: list[pd.DataFrame] = []
    for path in paths:
        frame = pd.read_csv(path)
        required = {"period", "change_date", "change", "file", "company"}
        missing = sorted(required.difference(frame.columns))
        if missing:
            raise ValueError(f"{path.name} missing columns: {missing}")
        frame["source_csv"] = path.name
        frame["source_row"] = np.arange(2, len(frame) + 2)
        frames.append(frame)
    raw = pd.concat(frames, ignore_index=True)
    raw["period"] = raw["period"].astype(str).str.strip()
    raw["company"] = raw["company"].astype(str).str.strip()
    raw["change_date"] = pd.to_datetime(raw["change_date"], errors="coerce")
    raw["snapshot_date"] = pd.to_datetime(raw["file"].astype(str).str.strip(), format="%m-%d-%Y", errors="coerce")
    raw["forecast_level"] = pd.to_numeric(raw["change"], errors="coerce")
    raw["target_id"] = raw["period"].map(period_target)
    if raw[["change_date", "snapshot_date", "forecast_level", "target_id"]].isna().any().any():
        bad = raw[raw[["change_date", "snapshot_date", "forecast_level", "target_id"]].isna().any(axis=1)]
        raise ValueError(f"Raw forecast rows are not fully parseable: {len(bad)}")
    if (raw["forecast_level"] <= 0).any():
        raise ValueError("Forecast levels must be positive before taking logs")
    raw = raw.sort_values(
        ["company", "period", "change_date", "snapshot_date", "source_csv", "source_row"],
        kind="stable",
    )
    period_events = raw.groupby(["company", "period", "change_date"], as_index=False).tail(1).copy()
    period_events["period_preference"] = period_events["period"].str.startswith("Q").astype("int8")
    period_events = period_events.sort_values(
        ["company", "target_id", "change_date", "period_preference", "period", "snapshot_date", "source_csv", "source_row"],
        kind="stable",
    )
    events = period_events.groupby(["company", "target_id", "change_date"], as_index=False).tail(1).copy()
    events["forecast_log"] = np.log(events["forecast_level"])
    events["target_id"] = events["target_id"].dt.strftime("%Y-%m-%d")
    events = events.sort_values(["company", "target_id", "change_date"], kind="stable").reset_index(drop=True)
    if events.duplicated(["company", "target_id", "change_date"]).any():
        raise ValueError("Canonical warm-up event key is not unique")
    return events[["company", "target_id", "change_date", "forecast_level", "forecast_log", "period", "source_csv", "source_row"]]


def prepare(panel: pd.DataFrame, events: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    frame = panel.copy()
    for column in [
        "first_report_on_panel_day", "sample_entry_with_preexisting_forecast",
        "risk_set_observed", "any_same_day_timing_ambiguous",
    ]:
        frame[column] = binary(frame[column])
    require(not frame.duplicated(KEY).any(), "duplicate panel key")
    require(frame["risk_set_observed"].all(), "risk set not observed")
    require(frame["revision_event"].isin([0, 1]).all(), "source event nonbinary")
    require(frame["decision_quarter"].eq(frame.date.dt.to_period("Q").astype(str)).all(), "quarter mismatch")
    require(frame.horizon_month_21d.eq(np.ceil(frame.horizon_fixing_days / 21)).all(), "horizon mismatch")
    first = frame.first_report_on_panel_day
    require(not frame.loc[first, "revision_event"].eq(1).any(), "first report marked revision")
    initial = frame.date.min()
    prior = (
        events.loc[events.change_date.lt(initial)]
        .groupby(["company", "target_id"], sort=False)
        .tail(1)[["company", "target_id", "forecast_level", "change_date"]]
        .rename(columns={"forecast_level": "warmup_prior_level", "change_date": "warmup_prior_date"})
    )
    frame = frame.merge(prior, on=["company", "target_id"], how="left", validate="many_to_one")
    recover = frame.forecast_level_lag1.isna() & frame.sample_entry_with_preexisting_forecast & ~first
    require(frame.loc[recover, "date"].eq(initial).all(), "warmup away from entry")
    require(frame.loc[recover, "warmup_prior_level"].notna().all(), "missing warmup prior")
    frame["forecast_level_prior_audited"] = frame.forecast_level_lag1.mask(recover, frame.warmup_prior_level)
    frame["lag_recovered"] = recover
    valid = frame.forecast_level.notna() & frame.forecast_level_prior_audited.notna()
    delta = frame.forecast_level - frame.forecast_level_prior_audited
    frame["eligible"] = valid
    frame["revision_event_audited"] = np.where(valid, frame.forecast_level.ne(frame.forecast_level_prior_audited).astype("int8"), np.nan)
    frame["revision_level_audited"] = delta.where(valid)
    frame["revision_bp_audited"] = (np.log(frame.forecast_level) - np.log(frame.forecast_level_prior_audited)) * 10000.0
    frame.loc[~valid, ["revision_bp_audited"]] = np.nan
    require(frame.loc[first, "eligible"].eq(False).all(), "first report eligible")
    require(frame.loc[~first, "eligible"].all(), "unresolved nonfirst prior")
    available = frame.forecast_level_lag1.notna()
    require(frame.loc[available, "revision_event"].eq(frame.loc[available, "revision_event_audited"]).all(), "event/levels mismatch")
    require(
        np.allclose(
            frame.loc[available, "revision_bp_audited"],
            frame.loc[available, "revision_log_panel"] * 10000.0,
            atol=1e-8,
            rtol=0,
        ),
        "log identity mismatch",
    )
    require(
        np.allclose(
            frame.loc[available, "revision_level_audited"],
            frame.loc[available, "revision_level_panel"],
            atol=1e-12,
            rtol=0,
        ),
        "level identity mismatch",
    )
    frame["event_changed_by_audit"] = frame.eligible & frame.revision_event.ne(frame.revision_event_audited)
    audit = {
        "input_rows": int(len(frame)),
        "first_reports_excluded": int(first.sum()),
        "missing_prior_before": int(frame.forecast_level_lag1.isna().sum()),
        "warmup_priors_recovered": int(recover.sum()),
        "revisions_recovered_at_entry": int(frame.event_changed_by_audit.sum()),
        "valid_prior_rows": int(frame.eligible.sum()),
        "canonical_events": int(len(events)),
    }
    expected = {
        "input_rows": 314633,
        "first_reports_excluded": 673,
        "missing_prior_before": 912,
        "warmup_priors_recovered": 239,
        "revisions_recovered_at_entry": 11,
        "valid_prior_rows": 313960,
    }
    for name, value in expected.items():
        if audit[name] != value:
            raise ValueError(f"{name} is {audit[name]}, recorded value is {value}")
    # baseline_common is the summary window only; the saved panel is the full frame.
    sample = BASELINE["sample"]
    if sample["max_horizon_fixing_days"] != 252:
        raise ValueError("baseline_common horizon is not 252")
    return frame, audit


def main() -> None:
    panel = pd.read_csv(FE_PANEL, usecols=COLS, low_memory=False)
    panel["date"] = pd.to_datetime(panel["date"])
    panel["target_id"] = panel["target_id"].astype(str)
    events = load_canonical_events()
    frame, audit = prepare(panel, events)
    frame.to_csv(OUTPUT, index=False, compression={"method": "gzip", "mtime": 0}, date_format="%Y-%m-%d")
    print(json.dumps(audit, indent=1))


if __name__ == "__main__":
    main()
