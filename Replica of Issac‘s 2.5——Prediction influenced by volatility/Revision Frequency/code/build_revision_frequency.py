#!/usr/bin/env python3
"""Build active-project revision-frequency plots from the FE analysis view."""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import PercentFormatter

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[1]
CONFIG_PATH = BASE / "config" / "revision_frequency.json"
OUTPUT = BASE / "output"
sys.path.insert(0, str(ROOT / "Two-Part Process Validation/Step 1 Zero Nonzero Revision Distribution/code"))
from corrected_revision_definition import apply_corrected_revision_definition


def sha256_file(path: Path) -> str:
    h = sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def load_config() -> dict[str, object]:
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    if config["sample"]["start_quarter"] != "2016Q1" or config["sample"]["end_quarter"] != "2021Q4":
        raise ValueError("This builder currently expects the confirmed 2016Q1–2021Q4 sample")
    if config["horizon_main"] != "horizon_month_21d":
        raise ValueError("This builder currently expects horizon_month_21d")
    return config


def fit_fe_levels(
    data: pd.DataFrame,
    *,
    dependent: str,
    group_keys: list[str],
    display_key: str,
    display_levels: list[str] | None = None,
    reference_levels: dict[str, str] | None = None,
    model_name: str,
    tolerance: float,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, object]]:
    """Fit treatment-coded WLS and return displayed FE levels plus cell fits."""
    reference_levels = reference_levels or {}
    grouped = data.groupby(group_keys, observed=True)[dependent].agg(
        raw_mean="mean", observations="size", events="sum"
    ).reset_index()
    levels: dict[str, list[str]] = {}
    for key in group_keys:
        observed = sorted(grouped[key].astype(str).unique())
        if key == display_key and display_levels is not None:
            if set(observed) != set(display_levels):
                raise ValueError(f"{model_name}: incomplete {display_key} grid")
            observed = display_levels
        reference = reference_levels.get(key, observed[0])
        if reference not in observed:
            raise ValueError(f"{model_name}: reference level missing for {key}: {reference}")
        levels[key] = [reference] + [value for value in observed if value != reference]

    columns = [np.ones(len(grouped))]
    terms = ["Intercept"]
    slices: dict[str, dict[str, int]] = {}
    width = 1
    for key in group_keys:
        slices[key] = {}
        for level in levels[key][1:]:
            slices[key][level] = width
            columns.append(grouped[key].astype(str).eq(level).to_numpy(float))
            terms.append(f"{key}[{level}]")
            width += 1
    x = np.column_stack(columns)
    y = grouped["raw_mean"].to_numpy(float)
    weights = grouped["observations"].to_numpy(float)
    sqrt_weights = np.sqrt(weights)
    beta, _, rank, _ = np.linalg.lstsq(x * sqrt_weights[:, None], y * sqrt_weights, rcond=None)
    if rank != x.shape[1] or not np.isfinite(beta).all():
        raise ValueError(f"{model_name}: FE design is not full rank or has non-finite coefficients")
    reference_beta = np.linalg.solve(
        (x * sqrt_weights[:, None]).T @ (x * sqrt_weights[:, None]),
        (x * sqrt_weights[:, None]).T @ (y * sqrt_weights),
    )
    max_fit_difference = float(np.max(np.abs(x @ beta - x @ reference_beta)))
    normal_equation_error = float(np.max(np.abs((x * sqrt_weights[:, None]).T @ ((y - x @ beta) * sqrt_weights))))
    if max_fit_difference > tolerance or normal_equation_error > tolerance:
        raise ValueError(f"{model_name}: independent WLS validation failed")

    displayed_rows: list[dict[str, object]] = []
    for level in levels[display_key]:
        value = float(beta[0])
        if level != levels[display_key][0]:
            value += float(beta[slices[display_key][level]])
        displayed_rows.append({display_key: level, "revision_frequency": value})
    displayed = pd.DataFrame(displayed_rows)

    grouped["fitted_revision_frequency"] = x @ beta
    grouped["residual"] = grouped["raw_mean"] - grouped["fitted_revision_frequency"]
    coefficients = pd.DataFrame({"term": terms, "estimate": beta})
    diagnostics: dict[str, object] = {
        "model": model_name,
        "dependent": dependent,
        "group_keys": group_keys,
        "display_effect": display_key,
        "cell_count": int(len(grouped)),
        "design_columns": int(x.shape[1]),
        "design_rank": int(rank),
        "reference_levels": {key: levels[key][0] for key in group_keys},
        "weights": "underlying row counts",
        "max_independent_wls_fitted_difference": max_fit_difference,
        "max_weighted_normal_equation_error": normal_equation_error,
        "raw_frequency_range": [float(grouped.raw_mean.min()), float(grouped.raw_mean.max())],
        "adjusted_frequency_range": [float(displayed.revision_frequency.min()), float(displayed.revision_frequency.max())],
    }
    return displayed, coefficients, {"diagnostics": diagnostics, "cells": grouped}


def plot_quarter(quarter: pd.DataFrame, output: Path) -> float:
    x = np.arange(len(quarter))
    fig, ax = plt.subplots(figsize=(12, 7.25), dpi=200)
    vol_ax = ax.twinx()
    outcome_line = ax.plot(
        x, quarter["revision_frequency"] * 100.0, "s--", color="#20252B",
        ms=4.5, lw=2.0, label="FE-adjusted revision frequency",
    )[0]
    volatility_line = vol_ax.plot(
        x, quarter["volatility_bp"], "o-", color="#2D6F9F",
        ms=3.5, lw=1.8, label="Lagged 20-day FX volatility",
    )[0]
    ticks = sorted(set(list(range(0, len(quarter), 2)) + [len(quarter) - 1]))
    ax.set_xticks(ticks, quarter["quarter"].iloc[ticks], rotation=45, ha="right")
    ax.set_xlabel("Forecast-decision calendar quarter")
    ax.set_ylabel("FE-adjusted revision frequency (%)")
    vol_ax.set_ylabel("Lagged 20-day FX volatility (bp)", color="#2D6F9F")
    vol_ax.tick_params(axis="y", colors="#2D6F9F")
    ax.yaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=1))
    lower = min(0.0, float(quarter.revision_frequency.min() * 100.0) * 1.1)
    upper = max(2.5, float(quarter.revision_frequency.max() * 100.0) * 1.2)
    ax.set_ylim(lower, upper)
    vol_ax.set_ylim(bottom=0)
    ax.grid(axis="y", color="#D8DEE7", linewidth=0.8)
    ax.grid(axis="x", visible=False)
    ax.spines["top"].set_visible(False)
    vol_ax.spines["top"].set_visible(False)
    ax.legend([outcome_line, volatility_line], [outcome_line.get_label(), volatility_line.get_label()], frameon=False, loc="upper left")
    correlation = float(quarter["revision_frequency"].corr(quarter["volatility_bp"]))
    ax.text(0.98, 0.94, f"Corr = {correlation:.2f} ({len(quarter)} quarters)", transform=ax.transAxes, ha="right")
    fig.suptitle("USD/CNY Revision Frequency across Observation Quarters", x=.09, y=.97, ha="left", fontsize=20, fontweight="bold", color="#17365D")
    fig.text(.09, .105, "Active panel; LPM with institution, horizon and quarter FE. Descriptive conditional level; no clipping or recentering.", fontsize=9.8, color="#A33A2B")
    fig.text(.09, .025, "Primary sample: 2016Q1–2021Q4; valid-prior denominator; first reports excluded by corrected Step 1 definition.\n"
             "Black: reference institution/horizon held fixed. Blue: unique observation-date mean of lagged 20-day volatility.", fontsize=9, color="#596579")
    fig.subplots_adjust(left=.10, right=.88, bottom=.31, top=.87)
    for ext in ["png", "pdf"]:
        fig.savefig(output / f"revision_frequency_across_quarters_h252.{ext}", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return correlation


def plot_horizon(horizon: pd.DataFrame, output: Path) -> None:
    colors = {"low": ("#2D6283", "o", "Low (bottom 25%)"), "mid": ("#8A9099", "s", "Mid (middle 50%)"), "high": ("#C74D4D", "^", "High (top 25%)")}
    fig, ax = plt.subplots(figsize=(12, 7.25), dpi=200)
    for state, (color, marker, label) in colors.items():
        subset = horizon[horizon["volatility_state"].eq(state)].sort_values("horizon_month_21d", ascending=False)
        if len(subset) != 12:
            raise ValueError(f"Expected 12 horizon bins for {state}")
        ax.plot(subset["horizon_month_21d"], subset["revision_frequency"] * 100.0, color=color, marker=marker, lw=2.0, ms=5, label=label)
    ax.set_xlim(12.35, .65)
    ax.set_xticks(range(12, 0, -1))
    lower = min(0.0, float(horizon.revision_frequency.min() * 100.0) * 1.1)
    upper = max(2.5, float(horizon.revision_frequency.max() * 100.0) * 1.2)
    ax.set_ylim(lower, upper)
    ax.yaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=1))
    ax.set_xlabel("Horizon (21 fixing-day months)")
    ax.set_ylabel("FE-adjusted revision frequency (%)")
    ax.grid(axis="y", color="#D8DDE5", linewidth=.8)
    ax.grid(axis="x", visible=False)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper right")
    fig.suptitle("USD/CNY Revision Frequency by Horizon and FX State", x=.09, y=.97, ha="left", fontsize=19, fontweight="bold", color="#17365D")
    fig.text(.09, .105, "Active panel; LPM with institution, quarter and horizon-state FE. Descriptive conditional levels only.", fontsize=9.8, color="#A33A2B")
    fig.text(.09, .025, "Primary sample: 2016Q1–2021Q4; states are observation-date lagged-volatility q25/q75 groups.\n"
             "Reference: earliest quarter, lexicographically first institution, horizon 1 / Low. Horizon 1 is sparse.", fontsize=9, color="#596579")
    fig.subplots_adjust(left=.10, right=.97, bottom=.27, top=.87)
    for ext in ["png", "pdf"]:
        fig.savefig(output / f"revision_frequency_by_horizon_volatility_h252.{ext}", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main() -> None:
    config = load_config()
    input_path = ROOT / config["input_panel"]
    input_hash_before = sha256_file(input_path)
    required = [
        "date", "company", "target_id", "revision_event", "first_report_on_panel_day",
        "horizon_month_21d", "risk_set_observed", "px_close_1d_volatility_20d_lag1_fixing_day",
        "institution_fe_id", "time_fe_quarter_id", "horizon_month_21d_fe_id",
    ]
    panel = pd.read_csv(input_path, compression="gzip", usecols=required, low_memory=False)
    panel["date"] = pd.to_datetime(panel["date"], errors="raise")
    panel["quarter"] = panel["date"].dt.to_period("Q").astype(str)
    panel = panel.loc[
        panel["quarter"].between(config["sample"]["start_quarter"], config["sample"]["end_quarter"])
        & panel["horizon_month_21d"].le(config["sample"]["max_horizon_fixing_days"])
        & panel["risk_set_observed"].astype(bool)
    ].copy()
    audit_path = ROOT / config["corrected_revision_audit"]
    panel, revision_audit = apply_corrected_revision_definition(panel, audit_path=audit_path)
    if panel.empty or panel.duplicated(["date", "company", "target_id"]).any():
        raise ValueError("Primary sample is empty or its date × company × target key is not unique")
    if not panel["revision_event"].isin([0, 1]).all():
        raise ValueError("revision_event must be binary")
    if panel.loc[panel["first_report_on_panel_day"].astype(bool), "revision_event"].ne(0).any():
        raise ValueError("A first report is marked as a revision")
    if panel.groupby("company")["institution_fe_id"].nunique().gt(1).any():
        raise ValueError("Institution FE mapping is not stable")
    if panel.groupby("quarter")["time_fe_quarter_id"].nunique().gt(1).any():
        raise ValueError("Quarter FE mapping is not stable")
    if panel.groupby("horizon_month_21d")["horizon_month_21d_fe_id"].nunique().gt(1).any():
        raise ValueError("Horizon FE mapping is not stable")

    volatility_column = config["volatility_source"]
    date_volatility = panel[["date", volatility_column]].copy()
    if date_volatility.groupby("date", observed=True)[volatility_column].nunique(dropna=False).gt(1).any():
        raise ValueError("Volatility is not unique at the observation-date level")
    date_volatility = date_volatility.drop_duplicates("date")
    date_volatility = date_volatility.loc[date_volatility[volatility_column].notna()].copy()
    q25, q75 = date_volatility[volatility_column].quantile(config["volatility_state_quantiles"])
    panel["volatility_state"] = np.select(
        [panel[volatility_column].le(q25), panel[volatility_column].gt(q75)],
        ["low", "high"], default="mid",
    )
    panel.loc[panel[volatility_column].isna(), "volatility_state"] = np.nan
    panel["volatility_state"] = panel["volatility_state"].astype("object")

    OUTPUT.mkdir(parents=True, exist_ok=True)
    quarter_effects, quarter_coefficients, quarter_fit = fit_fe_levels(
        panel, dependent="revision_event",
        group_keys=["company", "horizon_month_21d", "quarter"],
        display_key="quarter", model_name="quarter", tolerance=config["validation_tolerance"],
        reference_levels={"company": sorted(panel.company.unique())[0], "horizon_month_21d": str(int(panel.horizon_month_21d.min())), "quarter": "2016Q1"},
    )
    quarter_raw = panel.groupby("quarter", observed=True)["revision_event"].agg(raw_frequency="mean", observations="size", revision_events="sum").reset_index()
    quarter = quarter_raw.merge(quarter_effects, on="quarter", validate="one_to_one")
    quarter["revision_frequency_percent"] = quarter["revision_frequency"] * 100.0
    volatility_quarter = date_volatility.assign(quarter=date_volatility.date.dt.to_period("Q").astype(str)).groupby("quarter", observed=True)[volatility_column].mean().mul(10000).rename("volatility_bp").reset_index()
    quarter = quarter.merge(volatility_quarter, on="quarter", validate="one_to_one")
    quarter.to_csv(OUTPUT / "revision_frequency_across_quarters_h252.csv", index=False)
    quarter_coefficients.to_csv(OUTPUT / "revision_frequency_quarter_coefficients.csv", index=False)
    quarter_fit["cells"].to_csv(OUTPUT / "revision_frequency_quarter_cells.csv", index=False)

    horizon_panel = panel.loc[panel["volatility_state"].notna()].copy()
    horizon_panel["horizon_state"] = horizon_panel["horizon_month_21d"].astype(int).map(lambda value: f"{value:02d}") + "_" + horizon_panel["volatility_state"]
    horizon_levels = [f"{value:02d}_{state}" for value in range(1, 13) for state in ["low", "mid", "high"]]
    horizon_effects, horizon_coefficients, horizon_fit = fit_fe_levels(
        horizon_panel, dependent="revision_event",
        group_keys=["company", "quarter", "horizon_state"], display_key="horizon_state",
        display_levels=horizon_levels, model_name="horizon_state", tolerance=config["validation_tolerance"],
        reference_levels={"company": sorted(panel.company.unique())[0], "quarter": "2016Q1", "horizon_state": "01_low"},
    )
    horizon_raw = horizon_panel.groupby(["horizon_month_21d", "volatility_state"], observed=True).agg(
        raw_frequency=("revision_event", "mean"), observations=("revision_event", "size"),
        revision_events=("revision_event", "sum"), institutions=("company", "nunique"),
        fixing_dates=("date", "nunique"),
    ).reset_index()
    horizon_effects["horizon_month_21d"] = horizon_effects["horizon_state"].str[:2].astype(int)
    horizon_effects["volatility_state"] = horizon_effects["horizon_state"].str[3:]
    horizon = horizon_raw.merge(horizon_effects.drop(columns="horizon_state"), on=["horizon_month_21d", "volatility_state"], validate="one_to_one")
    horizon["revision_frequency_percent"] = horizon["revision_frequency"] * 100.0
    horizon.to_csv(OUTPUT / "revision_frequency_by_horizon_volatility_h252.csv", index=False)
    horizon_coefficients.to_csv(OUTPUT / "revision_frequency_horizon_state_coefficients.csv", index=False)
    horizon_fit["cells"].to_csv(OUTPUT / "revision_frequency_horizon_state_cells.csv", index=False)

    correlation = plot_quarter(quarter, OUTPUT)
    plot_horizon(horizon, OUTPUT)
    if sha256_file(input_path) != input_hash_before:
        raise ValueError("Input FE panel changed during execution")

    metadata = {
        "spec_id": config["spec_id"],
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "command": f"{sys.executable} {Path(__file__).relative_to(ROOT)}",
        "python_version": sys.version,
        "platform": platform.platform(),
        "packages": {"numpy": np.__version__, "pandas": pd.__version__, "matplotlib": matplotlib.__version__},
        "input": {"path": str(input_path.relative_to(ROOT)), "sha256": input_hash_before},
        "sample": {
            "rows": int(len(panel)), "revision_events": int(panel.revision_event.sum()),
            "institutions": int(panel.company.nunique()), "targets": int(panel.target_id.nunique()),
            "dates": int(panel.date.nunique()), "quarters": int(panel.quarter.nunique()),
            "date_min": str(panel.date.min().date()), "date_max": str(panel.date.max().date()),
            "first_reports": int(panel.first_report_on_panel_day.astype(bool).sum()),
            "first_report_revisions": int(((panel.first_report_on_panel_day.astype(bool)) & panel.revision_event.eq(1)).sum()),
        },
        "revision_definition": revision_audit,
        "volatility_state": {
            "source": volatility_column, "unique_dates_with_state": int(len(date_volatility)),
            "q25": float(q25), "q75": float(q75),
            "horizon_state_rows": int(len(horizon_panel)),
        },
        "models": {
            "quarter": quarter_fit["diagnostics"],
            "horizon_state": horizon_fit["diagnostics"],
        },
        "outputs": {"quarter_rows": int(len(quarter)), "horizon_state_rows": int(len(horizon))},
        "quarter_volatility_correlation": correlation,
        "validation": {
            "input_unchanged": True, "sample_key_unique": True, "revision_event_binary": True,
            "first_reports_excluded_from_denominator": True, "same_value_updates_nonrevisions": True,
            "panel_entry_priors_recovered": True, "all_36_horizon_state_cells_present": True,
            "adjusted_values_finite": bool(np.isfinite(quarter.revision_frequency).all() and np.isfinite(horizon.revision_frequency).all()),
            "no_post_estimation_clipping": True, "no_target_fe": True,
        },
        "limitations": [
            "Linear probability predictions are descriptive conditional levels and are not clipped to [0,1].",
            "Horizon 1 has sparse support; support is retained and reported in the cell output.",
            "The FE normalization follows the documented project convention, not a verified Isaac program.",
        ],
        "code_sha256": sha256_file(Path(__file__)),
        "config_sha256": sha256_file(CONFIG_PATH),
        "shared_revision_definition_code_sha256": sha256_file(ROOT / "Two-Part Process Validation/Step 1 Zero Nonzero Revision Distribution/code/corrected_revision_definition.py"),
    }
    metadata_path = OUTPUT / "revision_frequency_metadata.json"
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    artifacts = [(Path(__file__), "code"), (CONFIG_PATH, "config"), (BASE / "README.md", "specification"), (input_path, "input"), (ROOT / "Two-Part Process Validation/Step 1 Zero Nonzero Revision Distribution/code/corrected_revision_definition.py", "shared_code")]
    artifacts.extend((path, "generated") for path in OUTPUT.iterdir() if path.is_file())
    manifest = pd.DataFrame([
        {"path": str(path.relative_to(ROOT)), "sha256": sha256_file(path), "role": role}
        for path, role in artifacts
    ]).drop_duplicates("path").sort_values("path")
    manifest.to_csv(BASE / "SOURCE_MANIFEST.csv", index=False)
    print(json.dumps({"sample": metadata["sample"], "volatility_state": metadata["volatility_state"], "outputs": metadata["outputs"], "validation": metadata["validation"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
