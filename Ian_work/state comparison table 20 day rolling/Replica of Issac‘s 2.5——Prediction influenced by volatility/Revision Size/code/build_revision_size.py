#!/usr/bin/env python3
"""Build active-project absolute revision-size plots from the FE analysis view."""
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

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[1]
CONFIG_PATH = BASE / "config" / "revision_size.json"
OUTPUT = BASE / "output"
sys.path.insert(0, str(ROOT / "Two-Part Process Validation/Step 1 Zero Nonzero Revision Distribution/code"))
from corrected_revision_definition import apply_corrected_revision_definition


def sha256_file(path: Path) -> str:
    h = sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def fit_fe_levels(data: pd.DataFrame, *, group_keys: list[str], display_key: str,
                  display_levels: list[str] | None, reference_levels: dict[str, str],
                  model_name: str, tolerance: float) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, object]]:
    grouped = data.groupby(group_keys, observed=True)["revision_size_bp"].agg(
        raw_mean="mean", observations="size", revision_events="size"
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
            raise ValueError(f"{model_name}: missing reference level for {key}: {reference}")
        levels[key] = [reference] + [value for value in observed if value != reference]

    columns = [np.ones(len(grouped))]
    terms = ["Intercept"]
    display_columns: dict[str, int] = {}
    width = 1
    for key in group_keys:
        for level in levels[key][1:]:
            columns.append(grouped[key].astype(str).eq(level).to_numpy(float))
            terms.append(f"{key}[{level}]")
            if key == display_key:
                display_columns[level] = width
            width += 1
    x = np.column_stack(columns)
    y = grouped["raw_mean"].to_numpy(float)
    weights = grouped["observations"].to_numpy(float)
    sqrt_weights = np.sqrt(weights)
    xw = x * sqrt_weights[:, None]
    yw = y * sqrt_weights
    beta, _, rank, _ = np.linalg.lstsq(xw, yw, rcond=None)
    if rank != x.shape[1] or not np.isfinite(beta).all():
        raise ValueError(f"{model_name}: FE design is not full rank or has non-finite coefficients")
    reference_beta = np.linalg.solve(xw.T @ xw, xw.T @ yw)
    max_fit_difference = float(np.max(np.abs(x @ beta - x @ reference_beta)))
    normal_equation_error = float(np.max(np.abs(xw.T @ (yw - xw @ beta))))
    normal_equation_relative = normal_equation_error / max(1.0, float(np.sum(np.abs(yw))))
    if max_fit_difference > tolerance or normal_equation_relative > tolerance:
        raise ValueError(f"{model_name}: independent WLS validation failed")

    displayed_rows: list[dict[str, object]] = []
    for level in levels[display_key]:
        value = float(beta[0])
        if level != levels[display_key][0]:
            value += float(beta[display_columns[level]])
        displayed_rows.append({display_key: level, "revision_size_bp": value})
    displayed = pd.DataFrame(displayed_rows)
    grouped["fitted_revision_size_bp"] = x @ beta
    grouped["residual"] = grouped["raw_mean"] - grouped["fitted_revision_size_bp"]
    coefficients = pd.DataFrame({"term": terms, "estimate_revision_size_bp": beta})
    diagnostics = {
        "model": model_name,
        "dependent": "revision_size_bp",
        "group_keys": group_keys,
        "display_effect": display_key,
        "cell_count": int(len(grouped)),
        "design_columns": int(x.shape[1]),
        "design_rank": int(rank),
        "reference_levels": {key: levels[key][0] for key in group_keys},
        "weights": "underlying revision-event row counts",
        "max_independent_wls_fitted_difference_bp": max_fit_difference,
        "max_weighted_normal_equation_error": normal_equation_error,
        "max_weighted_normal_equation_relative_error": normal_equation_relative,
        "raw_size_range_bp": [float(grouped.raw_mean.min()), float(grouped.raw_mean.max())],
        "adjusted_size_range_bp": [float(displayed.revision_size_bp.min()), float(displayed.revision_size_bp.max())],
    }
    return displayed, coefficients, {"diagnostics": diagnostics, "cells": grouped}


def plot_quarter(quarter: pd.DataFrame, output: Path) -> float:
    x = np.arange(len(quarter))
    fig, ax = plt.subplots(figsize=(12, 7.25), dpi=200)
    vol_ax = ax.twinx()
    size_line = ax.plot(x, quarter.revision_size_fe_bp, "s--", color="#20252B", ms=4.5, lw=2.0, label="FE-adjusted absolute revision size")[0]
    vol_line = vol_ax.plot(x, quarter.volatility_bp, "o-", color="#2D6F9F", ms=3.5, lw=1.8, label="Lagged 20-day FX volatility")[0]
    ticks = sorted(set(list(range(0, len(quarter), 2)) + [len(quarter) - 1]))
    ax.set_xticks(ticks, quarter.quarter.iloc[ticks], rotation=45, ha="right")
    ax.set_xlabel("Forecast-decision calendar quarter")
    ax.set_ylabel("FE-adjusted absolute revision size (log bp)")
    vol_ax.set_ylabel("Lagged 20-day FX volatility (bp)", color="#2D6F9F")
    vol_ax.tick_params(axis="y", colors="#2D6F9F")
    ax.set_ylim(bottom=0)
    vol_ax.set_ylim(bottom=0)
    ax.grid(axis="y", color="#D8DEE7", linewidth=.8)
    ax.grid(axis="x", visible=False)
    ax.spines["top"].set_visible(False); vol_ax.spines["top"].set_visible(False)
    ax.legend([size_line, vol_line], [size_line.get_label(), vol_line.get_label()], frameon=False, loc="upper left")
    correlation = float(quarter.revision_size_fe_bp.corr(quarter.volatility_bp))
    ax.text(.98, .94, f"Corr = {correlation:.2f} ({len(quarter)} quarters)", transform=ax.transAxes, ha="right")
    fig.suptitle("USD/CNY Revision Size across Observation Quarters", x=.09, y=.97, ha="left", fontsize=20, fontweight="bold", color="#17365D")
    fig.text(.09, .105, "Active panel; absolute revision size conditional on numerical revision. Descriptive conditional level; no recentering.", fontsize=9.8, color="#A33A2B")
    fig.text(.09, .025, "Primary sample: 2016Q1–2021Q4; revision-event sample only.\n"
             "Absolute change = |new forecast log − previous forecast log| × 10,000. Black: reference institution/horizon held fixed.", fontsize=9, color="#596579")
    fig.subplots_adjust(left=.10, right=.88, bottom=.31, top=.87)
    for ext in ["png", "pdf"]:
        fig.savefig(output / f"revision_size_across_quarters_h252.{ext}", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return correlation


def plot_horizon(horizon: pd.DataFrame, output: Path) -> None:
    colors = {"low": ("#2D6283", "o", "Low (bottom 25%)"), "mid": ("#8A9099", "s", "Mid (middle 50%)"), "high": ("#C74D4D", "^", "High (top 25%)")}
    fig, ax = plt.subplots(figsize=(12, 7.25), dpi=200)
    for state, (color, marker, label) in colors.items():
        subset = horizon[horizon.volatility_state.eq(state)].sort_values("horizon_month_21d", ascending=False)
        if len(subset) != 12:
            raise ValueError(f"Expected 12 horizon bins for {state}")
        ax.plot(subset.horizon_month_21d, subset.revision_size_fe_bp, color=color, marker=marker, lw=2.0, ms=5, label=label)
    ax.set_xlim(12.35, .65); ax.set_xticks(range(12, 0, -1)); ax.set_ylim(bottom=0)
    ax.set_xlabel("Horizon (21 fixing-day months)"); ax.set_ylabel("FE-adjusted absolute revision size (log bp)")
    ax.grid(axis="y", color="#D8DDE5", linewidth=.8); ax.grid(axis="x", visible=False)
    ax.spines[["top", "right"]].set_visible(False); ax.legend(frameon=False, loc="upper right")
    fig.suptitle("USD/CNY Revision Size by Horizon and FX State", x=.09, y=.97, ha="left", fontsize=19, fontweight="bold", color="#17365D")
    fig.text(.09, .105, "Active panel; absolute revision size conditional on numerical revision. Descriptive conditional levels only.", fontsize=9.8, color="#A33A2B")
    fig.text(.09, .025, "Primary sample: 2016Q1–2021Q4; states are assigned using full-risk-set observation-date q25/q75 groups.\n"
             "Reference: earliest quarter, lexicographically first revising institution, horizon 1 / Low. Horizon 1 is sparse.", fontsize=9, color="#596579")
    fig.subplots_adjust(left=.10, right=.97, bottom=.27, top=.87)
    for ext in ["png", "pdf"]:
        fig.savefig(output / f"revision_size_by_horizon_volatility_h252.{ext}", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main() -> None:
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    if config["sample"]["start_quarter"] != "2016Q1" or config["sample"]["end_quarter"] != "2021Q4":
        raise ValueError("Unexpected confirmed sample window")
    input_path = ROOT / config["input_panel"]
    input_hash_before = sha256_file(input_path)
    required = ["date", "company", "target_id", "revision_event", "revision_log_panel", "horizon_month_21d", "risk_set_observed", "px_close_1d_volatility_20d_lag1_fixing_day", "institution_fe_id", "time_fe_quarter_id", "horizon_month_21d_fe_id"]
    panel = pd.read_csv(input_path, compression="gzip", usecols=required, low_memory=False)
    panel.date = pd.to_datetime(panel.date, errors="raise")
    panel["quarter"] = panel.date.dt.to_period("Q").astype(str)
    panel = panel.loc[panel.quarter.between(config["sample"]["start_quarter"], config["sample"]["end_quarter"]) & panel.horizon_month_21d.le(config["sample"]["max_horizon_fixing_days"]) & panel.risk_set_observed.astype(bool)].copy()
    audit_path = ROOT / config["corrected_revision_audit"]
    panel, revision_audit = apply_corrected_revision_definition(panel, audit_path=audit_path)
    if panel.empty or panel.duplicated(["date", "company", "target_id"]).any():
        raise ValueError("Primary sample is empty or has duplicate keys")
    if not panel.revision_event.isin([0, 1]).all():
        raise ValueError("revision_event must be binary")
    if panel.loc[panel.revision_event.eq(1), "revision_bp_step1"].isna().any():
        raise ValueError("Corrected revision-event rows have missing revision size")
    if panel.loc[panel.revision_event.eq(1), "revision_bp_step1"].eq(0).any():
        raise ValueError("Revision-event rows contain zero revision size")
    if (panel.groupby("company")["institution_fe_id"].nunique().gt(1).any()
            or panel.groupby("quarter")["time_fe_quarter_id"].nunique().gt(1).any()
            or panel.groupby("horizon_month_21d")["horizon_month_21d_fe_id"].nunique().gt(1).any()):
        raise ValueError("FE mapping is not stable")

    vol_col = config["volatility_source"]
    date_volatility = panel[["date", vol_col]].copy()
    if date_volatility.groupby("date", observed=True)[vol_col].nunique(dropna=False).gt(1).any():
        raise ValueError("Volatility is not unique at the observation-date level")
    date_volatility = date_volatility.drop_duplicates("date")
    date_volatility = date_volatility.loc[date_volatility[vol_col].notna()].copy()
    q25, q75 = date_volatility[vol_col].quantile(config["volatility_state_quantiles"])
    panel["volatility_state"] = np.select([panel[vol_col].le(q25), panel[vol_col].gt(q75)], ["low", "high"], default="mid")
    panel.loc[panel[vol_col].isna(), "volatility_state"] = np.nan
    panel["volatility_state"] = panel["volatility_state"].astype("object")

    revision = panel.loc[panel.revision_event.eq(1)].copy()
    revision["revision_size_bp"] = revision.revision_bp_step1.abs()
    if not np.isfinite(revision.revision_size_bp).all() or revision.revision_size_bp.le(0).any():
        raise ValueError("Revision-size outcome is non-finite or non-positive")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    revising_companies = sorted(revision.company.unique())
    quarter_effects, quarter_coefficients, quarter_fit = fit_fe_levels(
        revision, group_keys=["company", "horizon_month_21d", "quarter"], display_key="quarter", display_levels=None,
        reference_levels={"company": revising_companies[0], "horizon_month_21d": str(int(revision.horizon_month_21d.min())), "quarter": "2016Q1"}, model_name="quarter", tolerance=config["validation_tolerance"])
    quarter_raw = revision.groupby("quarter", observed=True).revision_size_bp.agg(raw_mean_revision_size_bp="mean", observations="size", revision_events="size").reset_index()
    quarter = quarter_raw.merge(quarter_effects, on="quarter", validate="one_to_one").rename(columns={"revision_size_bp": "revision_size_fe_bp"})
    vol_quarter = date_volatility.assign(quarter=date_volatility.date.dt.to_period("Q").astype(str)).groupby("quarter", observed=True)[vol_col].mean().mul(10000).rename("volatility_bp").reset_index()
    quarter = quarter.merge(vol_quarter, on="quarter", validate="one_to_one")
    quarter.to_csv(OUTPUT / "revision_size_across_quarters_h252.csv", index=False)
    quarter_coefficients.to_csv(OUTPUT / "revision_size_quarter_coefficients.csv", index=False)
    quarter_fit["cells"].to_csv(OUTPUT / "revision_size_quarter_cells.csv", index=False)

    revision_state = revision.loc[revision.volatility_state.notna()].copy()
    revision_state["horizon_state"] = revision_state.horizon_month_21d.astype(int).map(lambda value: f"{value:02d}") + "_" + revision_state.volatility_state
    horizon_levels = [f"{value:02d}_{state}" for value in range(1, 13) for state in ["low", "mid", "high"]]
    horizon_effects, horizon_coefficients, horizon_fit = fit_fe_levels(
        revision_state, group_keys=["company", "quarter", "horizon_state"], display_key="horizon_state", display_levels=horizon_levels,
        reference_levels={"company": revising_companies[0], "quarter": "2016Q1", "horizon_state": "01_low"}, model_name="horizon_state", tolerance=config["validation_tolerance"])
    horizon_raw = revision_state.groupby(["horizon_month_21d", "volatility_state"], observed=True).agg(
        raw_mean_revision_size_bp=("revision_size_bp", "mean"), observations=("revision_size_bp", "size"),
        revision_events=("revision_size_bp", "size"), institutions=("company", "nunique"), fixing_dates=("date", "nunique")
    ).reset_index()
    horizon_effects["horizon_month_21d"] = horizon_effects.horizon_state.str[:2].astype(int)
    horizon_effects["volatility_state"] = horizon_effects.horizon_state.str[3:]
    horizon = horizon_raw.merge(horizon_effects.drop(columns="horizon_state"), on=["horizon_month_21d", "volatility_state"], validate="one_to_one")
    horizon = horizon.rename(columns={"revision_size_bp": "revision_size_fe_bp"})
    horizon.to_csv(OUTPUT / "revision_size_by_horizon_volatility_h252.csv", index=False)
    horizon_coefficients.to_csv(OUTPUT / "revision_size_horizon_state_coefficients.csv", index=False)
    horizon_fit["cells"].to_csv(OUTPUT / "revision_size_horizon_state_cells.csv", index=False)

    correlation = plot_quarter(quarter, OUTPUT)
    plot_horizon(horizon, OUTPUT)
    if sha256_file(input_path) != input_hash_before:
        raise ValueError("Input FE panel changed during execution")

    metadata = {
        "spec_id": config["spec_id"], "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "command": f"{sys.executable} {Path(__file__).relative_to(ROOT)}", "python_version": sys.version, "platform": platform.platform(),
        "packages": {"numpy": np.__version__, "pandas": pd.__version__, "matplotlib": matplotlib.__version__},
        "input": {"path": str(input_path.relative_to(ROOT)), "sha256": input_hash_before},
        "sample": {"risk_set_rows": int(len(panel)), "revision_rows": int(len(revision)), "institutions_in_risk_set": int(panel.company.nunique()), "revising_institutions": int(revision.company.nunique()), "targets": int(panel.target_id.nunique()), "dates": int(panel.date.nunique()), "quarters": int(panel.quarter.nunique()), "date_min": str(panel.date.min().date()), "date_max": str(panel.date.max().date()), "revision_events": int(panel.revision_event.sum()), "revision_state_rows": int(len(revision_state))},
        "revision_definition": revision_audit,
        "volatility_state": {"source": vol_col, "unique_dates_with_state": int(len(date_volatility)), "q25": float(q25), "q75": float(q75)},
        "models": {"quarter": quarter_fit["diagnostics"], "horizon_state": horizon_fit["diagnostics"]},
        "outputs": {"quarter_rows": int(len(quarter)), "horizon_state_rows": int(len(horizon))},
        "quarter_volatility_correlation": correlation,
        "validation": {"input_unchanged": True, "sample_key_unique": True, "revision_only": True, "revision_size_finite_positive": True, "all_36_horizon_state_cells_present": True, "adjusted_values_finite": bool(np.isfinite(quarter.revision_size_fe_bp).all() and np.isfinite(horizon.revision_size_fe_bp).all()), "no_post_estimation_clipping": True, "no_target_fe": True},
        "limitations": ["Absolute revision size does not distinguish upward from downward changes.", "Horizon 1 has sparse revision support; support is retained and reported.", "FE normalization follows the documented project convention, not a verified Isaac program."],
        "code_sha256": sha256_file(Path(__file__)), "config_sha256": sha256_file(CONFIG_PATH),
        "shared_revision_definition_code_sha256": sha256_file(ROOT / "Two-Part Process Validation/Step 1 Zero Nonzero Revision Distribution/code/corrected_revision_definition.py")
    }
    metadata_path = OUTPUT / "revision_size_metadata.json"
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    artifacts = [(Path(__file__), "code"), (CONFIG_PATH, "config"), (BASE / "README.md", "specification"), (input_path, "input"), (ROOT / "Two-Part Process Validation/Step 1 Zero Nonzero Revision Distribution/code/corrected_revision_definition.py", "shared_code")]
    artifacts.extend((path, "generated") for path in OUTPUT.iterdir() if path.is_file())
    manifest = pd.DataFrame([{"path": str(path.relative_to(ROOT)), "sha256": sha256_file(path), "role": role} for path, role in artifacts]).drop_duplicates("path").sort_values("path")
    manifest.to_csv(BASE / "SOURCE_MANIFEST.csv", index=False)
    print(json.dumps({"sample": metadata["sample"], "volatility_state": metadata["volatility_state"], "outputs": metadata["outputs"], "validation": metadata["validation"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
