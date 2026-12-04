#!/usr/bin/env python3
"""Build the strict cumulative fixing-deviation preset from bundled inputs.

The pipeline validates the received CPR pillar workbook, aligns transitions to
the canonical next fixing, estimates the memo's R1/R2/R3 rolling equation after
a 30-observation continuous-segment warm-up, and constructs strict cumulative exposure
for revisions with h <= 252. Missing DT/NT/close values and date mismatches are
unavailable and are never replaced by zero.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from datetime import datetime, timezone
import json
import platform
import sys

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "input"
DATA = ROOT / "data"
OUTPUT = ROOT / "output"
WORKBOOK = INPUT / "new_pillar1724.xlsx"
PANEL = INPUT / "daily_fixing_event_panel_exposure_20bp.csv.gz"
DAILY = DATA / "market_residual_fixing_deviation_regime_selected_30d.csv"
DAILY_DIAGNOSTICS = DATA / "market_residual_fixing_deviation_regime_selected_30d_diagnostics.json"
SEGMENT_AUDIT = DATA / "regime_segment_training_audit.csv"
FULL_PANEL = OUTPUT / "strict_cumulative_fixing_deviation_panel_h252.csv.gz"
STRICT_SAMPLE = OUTPUT / "strict_revision_sample_h252.csv.gz"
DIAGNOSTICS = OUTPUT / "strict_sample_diagnostics.json"
MANIFEST = ROOT / "SOURCE_MANIFEST.csv"
CONFIG_PATH = ROOT / "config" / "strict_pipeline.json"
CODE_PATH = Path(__file__).resolve()
REQUIRED = ["Date", "S_CP", "close", "StDT", "St+1NT", "Sbart+1"]


def digest(path: Path) -> str:
    h = sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def ols(y: np.ndarray, x: np.ndarray) -> tuple[np.ndarray, float, float]:
    design = np.column_stack([np.ones(len(x)), x])
    beta, _, rank, _ = np.linalg.lstsq(design, y, rcond=None)
    if rank != design.shape[1]:
        raise ValueError("Rolling design matrix is rank deficient")
    err = y - design @ beta
    sst = float(((y - y.mean()) ** 2).sum())
    r2 = np.nan if sst == 0 else 1.0 - float((err @ err) / sst)
    p = design.shape[1]
    adj = np.nan if not np.isfinite(r2) else 1.0 - (1.0 - r2) * (len(y) - 1) / (len(y) - p)
    return beta, r2, adj


def load_config() -> dict[str, object]:
    config = json.loads(CONFIG_PATH.read_text())
    if not isinstance(config.get("regime_rules"), list) or not config["regime_rules"]:
        raise ValueError("Config must define non-empty regime_rules")
    if not isinstance(config.get("regime_x_columns"), dict):
        raise ValueError("Config must define regime_x_columns")
    if config.get("training_scope") != "continuous_regime_segment":
        raise ValueError("Training must restart in each continuous regime segment")
    if config.get("regime_date_basis") != "next_fixing_date":
        raise ValueError("This repair preserves the existing next-fixing regime date basis")
    end_dates = pd.to_datetime([rule["end_date"] for rule in config["regime_rules"]])
    if end_dates.isna().any() or not end_dates.is_monotonic_increasing or end_dates.has_duplicates:
        raise ValueError("Regime segment end dates must be strictly increasing")
    return config


def regime_segment_for(date: pd.Timestamp, regime_rules: list[dict[str, str]]) -> int | None:
    """Identify a configured contiguous time segment, even when labels recur."""
    if pd.isna(date):
        return None
    for segment_id, rule in enumerate(regime_rules, start=1):
        if date <= pd.Timestamp(rule["end_date"]):
            return segment_id
    return None


def fit_daily_residuals(
    *, data: pd.DataFrame, config: dict[str, object], warmup_policy: str = "leave_missing",
) -> pd.DataFrame:
    """Fit segment-local rolling residuals, optionally filling the initial window."""
    if warmup_policy not in {"leave_missing", "initial_window_in_sample"}:
        raise ValueError("Unknown residual warm-up policy")
    fill_warmup = warmup_policy == "initial_window_in_sample"
    window = int(config["rolling_window"])
    records: list[dict[str, object]] = []
    usable = data.loc[data["transition_usable"]].sort_values("Date")
    if usable["regime_segment_id"].isna().any():
        raise ValueError("Usable transitions must have a regime segment")
    for segment_id, segment in usable.groupby("regime_segment_id", sort=True):
        if segment["regime"].nunique() != 1:
            raise ValueError("One continuous segment must use one regime equation")
        current_regime = segment["regime"].iloc[0]
        xcols = config["regime_x_columns"][current_regime]
        if len(segment) < window:
            continue
        initial_train = segment.iloc[:window]
        initial_fit = ols(
            y=initial_train["actual_fixing_change_log"].to_numpy(float),
            x=initial_train[xcols].to_numpy(float),
        ) if fill_warmup else None
        for position in range(0 if fill_warmup else window, len(segment)):
            row = segment.iloc[position]
            in_sample = fill_warmup and position < window
            train = initial_train if in_sample else segment.iloc[position - window:position]
            if not train["regime_segment_id"].eq(segment_id).all():
                raise ValueError("Training window crosses a continuous regime boundary")
            if not in_sample and not train["next_fixing_date"].lt(row["next_fixing_date"]).all():
                raise ValueError("Training window contains a current or future realization")
            beta, r2, adj = initial_fit if in_sample else ols(
                y=train["actual_fixing_change_log"].to_numpy(float),
                x=train[xcols].to_numpy(float),
            )
            predicted = float(beta[0] + row[xcols].to_numpy(float) @ beta[1:])
            actual = float(row["actual_fixing_change_log"])
            records.append({
                "fixing_date": row["next_fixing_date"],
                "predictor_date": row["Date"],
                "workbook_next_date": row["workbook_next_date"],
                "regime": current_regime,
                "regime_segment_id": int(segment_id),
                "training_start_date": train["Date"].iloc[0],
                "training_end_date": train["Date"].iloc[-1],
                "training_first_fixing_date": train["next_fixing_date"].iloc[0],
                "training_last_fixing_date": train["next_fixing_date"].iloc[-1],
                "training_observations": window,
                "prior_usable_transitions_in_segment": position,
                "actual_fixing_change_log": actual,
                "predicted_fixing_change_log": predicted,
                "market_residual_fd_log": actual - predicted,
                "market_residual_fd_bp": 10000.0 * (actual - predicted),
                "current_fixing_usdcny": row["S_CP"],
                "actual_next_fixing_usdcny": row["next_fixing_usdcny"],
                "close_usdcny": row["close"],
                "daytime_constructed_usdcny": row["StDT"],
                "overnight_constructed_usdcny": row["St+1NT"],
                "basket_constructed_usdcny": row["Sbart+1"],
                "close_gap_log": row["close_gap_log"],
                "overnight_gap_log": row["overnight_gap_log"],
                "daytime_gap_log": row["daytime_gap_log"],
                "basket_gap_log": row["basket_gap_log"],
                "training_r2": r2,
                "training_adjusted_r2": adj,
                "coef_constant": beta[0],
                **{f"coef_{c}": v for c, v in zip(xcols, beta[1:])},
                "date_alignment_status": row["date_alignment_status"],
                **({
                    "residual_origin": "in_sample_warmup" if in_sample else "out_of_sample_rolling",
                    "training_includes_current": int(in_sample),
                    "training_uses_future_realizations": int(train["next_fixing_date"].max() > row["next_fixing_date"]),
                    "residual_available_fixing_date": max(row["next_fixing_date"], train["next_fixing_date"].max()),
                } if fill_warmup else {}),
            })
    return pd.DataFrame(records)


def prepare_daily_transitions(*, config: dict[str, object]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Read immutable sources and apply the common timing and eligibility contract."""
    regime_rules = config["regime_rules"]
    raw = pd.read_excel(WORKBOOK)
    missing = sorted(set(REQUIRED) - set(raw.columns))
    if missing:
        raise ValueError(f"Workbook missing required columns: {missing}")
    raw["Date"] = pd.to_datetime(raw["Date"], errors="raise")
    if raw["Date"].duplicated().any() or raw["Date"].isna().any():
        raise ValueError("Workbook Date must be a unique non-missing key")
    raw = raw.sort_values("Date").reset_index(drop=True)
    for c in REQUIRED[1:]:
        raw[c] = pd.to_numeric(raw[c], errors="coerce")
    if (raw[REQUIRED[1:]].dropna() <= 0).any().any():
        raise ValueError("Observed rates and pillars must be positive")

    panel_dates = pd.read_csv(PANEL, usecols=["date", "central_parity_usdcny"], compression="gzip")
    panel_dates["date"] = pd.to_datetime(panel_dates["date"], errors="raise")
    calendar = panel_dates.drop_duplicates("date").sort_values("date").reset_index(drop=True)
    calendar["central_parity_usdcny"] = pd.to_numeric(calendar["central_parity_usdcny"], errors="raise")
    calendar["next_fixing_date"] = calendar["date"].shift(-1)
    calendar["next_fixing_usdcny"] = calendar["central_parity_usdcny"].shift(-1)

    data = raw.merge(calendar[["date", "next_fixing_date", "next_fixing_usdcny"]], left_on="Date", right_on="date", how="left", validate="one_to_one").drop(columns="date")
    data["workbook_next_date"] = data["Date"].shift(-1)
    data["canonical_date_match"] = data["workbook_next_date"].eq(data["next_fixing_date"])
    data["regime_segment_id"] = pd.array(
        data["next_fixing_date"].map(lambda value: regime_segment_for(value, regime_rules)),
        dtype="Int64",
    )
    segment_labels = {index: rule["label"] for index, rule in enumerate(regime_rules, start=1)}
    data["regime"] = data["regime_segment_id"].map(segment_labels)
    data["date_alignment_status"] = np.select([data["next_fixing_date"].isna(), data["canonical_date_match"]], ["no_canonical_next_fixing", "aligned"], default="date_mismatch")
    data["actual_fixing_change_log"] = np.log(data["next_fixing_usdcny"] / data["S_CP"])
    data["close_gap_log"] = np.log(data["close"] / data["S_CP"])
    data["overnight_gap_log"] = np.log(data["St+1NT"] / data["S_CP"])
    data["daytime_gap_log"] = np.log(data["StDT"] / data["S_CP"])
    data["basket_gap_log"] = np.log(data["Sbart+1"] / data["S_CP"])
    gap_cols = ["actual_fixing_change_log", "close_gap_log", "overnight_gap_log", "daytime_gap_log", "basket_gap_log"]
    data["transition_usable"] = data["date_alignment_status"].eq("aligned") & data["regime"].notna() & data[gap_cols].notna().all(axis=1)
    return raw, data


def construct_daily(config: dict[str, object]) -> tuple[pd.DataFrame, dict[str, object]]:
    window = int(config["rolling_window"])
    regime_rules = config["regime_rules"]
    raw, data = prepare_daily_transitions(config=config)

    result = fit_daily_residuals(data=data, config=config)
    if result.empty or result["fixing_date"].duplicated().any():
        raise ValueError("Daily output is empty or fixing_date is not unique")
    result = result.sort_values("fixing_date").reset_index(drop=True)
    reconstructed = np.log(result["actual_next_fixing_usdcny"] / (result["current_fixing_usdcny"] * np.exp(result["predicted_fixing_change_log"])))
    if not np.allclose(reconstructed, result["market_residual_fd_log"], atol=1e-12):
        raise ValueError("Residual identity failed")
    DATA.mkdir(exist_ok=True)
    result.to_csv(DAILY, index=False, date_format="%Y-%m-%d")
    segment_rows = []
    for segment_id, rule in enumerate(regime_rules, start=1):
        segment = data.loc[data["regime_segment_id"].eq(segment_id) & data["transition_usable"]]
        predicted = result.loc[result["regime_segment_id"].eq(segment_id)]
        expected_predictions = max(len(segment) - window, 0)
        if len(predicted) != expected_predictions:
            raise ValueError("Segment residual count does not match its own warm-up")
        segment_rows.append({
            "regime_segment_id": segment_id,
            "regime": rule["label"],
            "configured_start_fixing_date": None if segment_id == 1 else
                (pd.Timestamp(regime_rules[segment_id - 2]["end_date"]) + pd.Timedelta(days=1)).date().isoformat(),
            "configured_end_fixing_date": rule["end_date"],
            "usable_transitions": int(len(segment)),
            "warmup_transitions": min(int(len(segment)), window),
            "daily_residual_rows": int(len(predicted)),
            "first_residual_fixing_date": None if predicted.empty else predicted["fixing_date"].min().date().isoformat(),
            "last_residual_fixing_date": None if predicted.empty else predicted["fixing_date"].max().date().isoformat(),
        })
    pd.DataFrame(segment_rows).to_csv(SEGMENT_AUDIT, index=False)
    diagnostics = {"config_sha256": digest(CONFIG_PATH), "rolling_window": window, "workbook_sha256": digest(WORKBOOK), "calendar_source": str(PANEL.relative_to(ROOT)), "workbook_rows": int(len(raw)), "source_missing_rows": int(raw[REQUIRED[1:]].isna().any(axis=1).sum()), "source_missing_dates": raw.loc[raw[REQUIRED[1:]].isna().any(axis=1), "Date"].dt.strftime("%Y-%m-%d").tolist(), "calendar_date_mismatches": int(data["date_alignment_status"].eq("date_mismatch").sum()), "calendar_date_mismatch_dates": data.loc[data["date_alignment_status"].eq("date_mismatch"), "Date"].dt.strftime("%Y-%m-%d").tolist(), "aligned_usable_transitions": int(data["transition_usable"].sum()), "daily_residual_rows": int(len(result)), "daily_first_fixing_date": result["fixing_date"].min().date().isoformat(), "daily_last_fixing_date": result["fixing_date"].max().date().isoformat(), "regime_residual_rows": result["regime"].value_counts().to_dict(), "regime_rule": "configured historical regime dates; configured prior usable transitions within the same regime"}
    diagnostics.update({
        "spec_id": config["spec_id"],
        "training_scope": config["training_scope"],
        "regime_date_basis": config["regime_date_basis"],
        "regime_rule": "configured historical dates; prior usable transitions within the same continuous segment only",
        "segment_training_audit": segment_rows,
        "validation": {"segment_windows_checked": True, "segment_warmup_counts_checked": True,
                       "strictly_prior_training_realizations": True},
    })
    DAILY_DIAGNOSTICS.write_text(json.dumps(diagnostics, indent=2) + "\n")
    return result, diagnostics


def construct_cumulative(
    daily: pd.DataFrame, config: dict[str, object], *, write_outputs: bool = True,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, object]]:
    panel = pd.read_csv(PANEL, compression="gzip", low_memory=False)
    panel["date"] = pd.to_datetime(panel["date"], errors="raise")
    panel["previous_forecast_reset_date"] = pd.to_datetime(panel["previous_forecast_reset_date"], errors="coerce")
    max_horizon = int(config["max_horizon_fixing_days"])
    panel = panel.loc[panel["horizon_fixing_days"].le(max_horizon)].copy()
    keys = ["date", "company", "target_id"]
    if panel.duplicated(keys).any():
        raise ValueError("Panel key is not unique")
    fixing = panel[["fixing_day_index", "date"]].drop_duplicates().sort_values("fixing_day_index").reset_index(drop=True)
    expected = np.arange(len(fixing))
    if not np.array_equal(fixing["fixing_day_index"].to_numpy(), expected):
        raise ValueError("Filtered panel fixing_day_index is not contiguous")
    fixing["daily_fd_log"] = fixing["date"].map(daily.set_index("fixing_date")["market_residual_fd_log"])
    values = fixing["daily_fd_log"].to_numpy(float)
    prefix_sum = np.r_[0.0, np.cumsum(np.where(np.isfinite(values), values, 0.0))]
    prefix_obs = np.r_[0, np.cumsum(np.isfinite(values).astype(int))]
    current = panel["fixing_day_index"].to_numpy(int)
    reset = panel["previous_forecast_reset_fixing_day_index"].to_numpy(float)
    has_reset = np.isfinite(reset)
    reset_i = np.where(has_reset, reset, 0).astype(int)
    endpoint = current - 1
    expected_days = np.maximum(endpoint - reset_i, 0)
    positive = endpoint >= 0
    partial = np.zeros(len(panel))
    observed = np.zeros(len(panel), dtype=int)
    partial[positive] = prefix_sum[endpoint[positive] + 1] - prefix_sum[reset_i[positive] + 1]
    observed[positive] = prefix_obs[endpoint[positive] + 1] - prefix_obs[reset_i[positive] + 1]
    missing = expected_days - observed
    first_residual = int(fixing.loc[fixing["daily_fd_log"].notna(), "fixing_day_index"].min())
    complete = has_reset & (missing == 0) & (current >= first_residual)
    panel["market_residual_interval_expected_days_tm1"] = pd.array(np.where(has_reset, expected_days, np.nan), dtype="Int64")
    panel["market_residual_interval_observed_days_tm1"] = pd.array(np.where(has_reset, observed, np.nan), dtype="Int64")
    panel["market_residual_interval_missing_days_tm1"] = pd.array(np.where(has_reset, missing, np.nan), dtype="Int64")
    panel["Z_FD_market_residual_strict_tm1_log"] = np.where(complete, partial, np.nan)
    panel["Z_FD_market_residual_strict_tm1_bp"] = 10000.0 * panel["Z_FD_market_residual_strict_tm1_log"]
    panel["Z_FD_market_residual_interval_complete_tm1"] = complete.astype("int8")
    panel["daily_residual_available"] = panel["date"].isin(set(daily["fixing_date"])).astype("int8")
    if "revision_event" not in panel:
        panel["revision_event"] = panel["numerical_revision_today"].fillna(0).astype(bool).astype("int8")
    revisions = panel["revision_event"].eq(1)
    strict_sample = panel.loc[revisions & complete].copy()
    if write_outputs:
        panel.to_csv(FULL_PANEL, index=False, compression="gzip")
        strict_sample.to_csv(STRICT_SAMPLE, index=False, compression="gzip")
    diag = {"config_sha256": digest(CONFIG_PATH), "max_horizon_fixing_days": max_horizon, "panel_rows_horizon_le_max": int(len(panel)), "revision_events_horizon_le_max": int(revisions.sum()), "strict_revision_events": int(len(strict_sample)), "strict_revision_share": float(len(strict_sample) / revisions.sum()), "strict_definition": "configured maximum horizon; revision_event == 1; every residual in previous_reset < tau <= t-1 observed", "zero_fill": False, "first_daily_residual_fixing_date": daily["fixing_date"].min().date().isoformat(), "last_daily_residual_fixing_date": daily["fixing_date"].max().date().isoformat()}
    if write_outputs:
        DIAGNOSTICS.write_text(json.dumps(diag, indent=2) + "\n")
    return panel, strict_sample, diag


def main() -> None:
    config = load_config()
    input_hashes_before = {str(path.relative_to(ROOT)): digest(path) for path in (WORKBOOK, PANEL)}
    daily, daily_diag = construct_daily(config)
    _, strict, diag = construct_cumulative(daily, config)
    input_hashes_after = {str(path.relative_to(ROOT)): digest(path) for path in (WORKBOOK, PANEL)}
    if input_hashes_before != input_hashes_after:
        raise ValueError("Immutable FD inputs changed during execution")
    diag.update({
        "spec_id": config["spec_id"],
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "effective_config": config,
        "command": f'{sys.executable} "{CODE_PATH}"',
        "input_hashes": input_hashes_before,
        "code_sha256": digest(CODE_PATH),
        "environment": {"python": sys.version, "executable": sys.executable,
                        "platform": platform.platform(), "numpy": np.__version__,
                        "pandas": pd.__version__, "openpyxl": __import__("openpyxl").__version__,
                        "dependency_lock": None},
        "validation": {**daily_diag["validation"], "input_hashes_unchanged": True},
        "limitations": ["Warm-up residuals remain missing in this retained gap version; the filling entry point is separate.",
                        "Inherited regime-date basis and source-missing/calendar exclusions are preserved.",
                        "Downstream regressions and reports have not been rerun with the corrected FD.",
                        "No resolved dependency lock is available."],
    })
    DIAGNOSTICS.write_text(json.dumps(diag, indent=2) + "\n")
    rows = []
    for path, role in [(CODE_PATH, "code"), (CONFIG_PATH, "config"), (WORKBOOK, "input"), (PANEL, "input"), (DAILY, "derived"), (DAILY_DIAGNOSTICS, "derived"), (SEGMENT_AUDIT, "derived"), (FULL_PANEL, "derived"), (STRICT_SAMPLE, "derived"), (DIAGNOSTICS, "derived")]:
        rows.append({"path": str(path.relative_to(ROOT)), "sha256": digest(path), "role": role})
    pd.DataFrame(rows).to_csv(MANIFEST, index=False)
    print(json.dumps({**daily_diag, **diag}, indent=2))


if __name__ == "__main__":
    main()
