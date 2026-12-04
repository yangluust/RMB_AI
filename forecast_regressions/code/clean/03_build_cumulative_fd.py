#!/usr/bin/env python3
"""Net cumulative fixing deviation from the packaged daily primary.

cumulative_fd_log is the sum of daily_fd_log on
previous_forecast_reset < tau <= t-1. An interval with any missing day, or
with no reset, is missing. This is the sum in verify_primary_fd.py. The
retired make_panel helper is not in the tree, so this script does not call
build_primary_fd.py.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import CLEAN, RAW  # noqa: E402

EVENT = RAW / "daily_fixing_event_panel_exposure_20bp.csv.gz"
DAILY = RAW / "daily_fd_primary.csv"
OUTPUT = CLEAN / "cumulative_fd_panel.csv.gz"
MAX_HORIZON = 252


def main() -> None:
    source = pd.read_csv(
        EVENT,
        usecols=[
            "date", "company", "target_id", "horizon_fixing_days", "fixing_day_index",
            "previous_forecast_reset_fixing_day_index", "central_parity_usdcny",
        ],
        low_memory=False,
    )
    source["date"] = pd.to_datetime(source["date"])
    source = source.loc[source["horizon_fixing_days"].le(MAX_HORIZON)].copy()
    key = ["date", "company", "target_id"]
    if source.duplicated(key).any():
        raise ValueError("event panel key is not unique after the horizon filter")

    daily = pd.read_csv(DAILY, usecols=["fixing_date", "daily_fd_log"])
    daily["fixing_date"] = pd.to_datetime(daily["fixing_date"])
    calendar = (
        source[["date", "fixing_day_index"]]
        .drop_duplicates()
        .sort_values("fixing_day_index")
        .rename(columns={"date": "fixing_date"})
    )
    if not calendar["fixing_date"].is_unique or not calendar["fixing_day_index"].is_unique:
        raise ValueError("fixing calendar is not unique")
    if not np.array_equal(calendar["fixing_day_index"].to_numpy(), np.arange(len(calendar))):
        raise ValueError("fixing_day_index is not the calendar position")
    calendar = calendar.merge(daily, on="fixing_date", how="left", validate="one_to_one")
    missing_dates = set(daily["fixing_date"]) - set(calendar["fixing_date"])
    if missing_dates:
        raise ValueError(f"{len(missing_dates)} daily FD dates are absent from the panel calendar")

    values = calendar["daily_fd_log"].to_numpy(float)
    finite = np.isfinite(values)
    first = int(np.flatnonzero(finite)[0])
    prefix_sum = np.r_[0.0, np.cumsum(np.where(finite, values, 0.0))]
    prefix_obs = np.r_[0, np.cumsum(finite.astype(int))]

    current = source["fixing_day_index"].to_numpy(int)
    reset = source["previous_forecast_reset_fixing_day_index"].to_numpy(float)
    has_reset = np.isfinite(reset)
    reset_i = np.where(has_reset, reset, 0).astype(int)
    if (has_reset & ~((reset_i >= 0) & (reset_i < current))).any():
        raise ValueError("a reset index is not strictly before the observation")
    endpoint = current - 1
    expected_days = np.maximum(endpoint - reset_i, 0)
    positive = endpoint >= 0
    partial = np.zeros(len(source))
    observed = np.zeros(len(source), dtype=int)
    partial[positive] = prefix_sum[endpoint[positive] + 1] - prefix_sum[reset_i[positive] + 1]
    observed[positive] = prefix_obs[endpoint[positive] + 1] - prefix_obs[reset_i[positive] + 1]
    complete = has_reset & ((expected_days - observed) == 0) & (current >= first)

    out = source[key].copy()
    out["cumulative_fd_log"] = np.where(complete, partial, np.nan)
    out["cumulative_fd_bp"] = out["cumulative_fd_log"] * 10000.0
    out.to_csv(OUTPUT, index=False, compression={"method": "gzip", "mtime": 0}, date_format="%Y-%m-%d")
    audit = {
        "rows": int(len(out)),
        "available": int(out["cumulative_fd_bp"].notna().sum()),
        "output": str(OUTPUT),
    }
    print(json.dumps(audit, indent=1))


if __name__ == "__main__":
    main()
