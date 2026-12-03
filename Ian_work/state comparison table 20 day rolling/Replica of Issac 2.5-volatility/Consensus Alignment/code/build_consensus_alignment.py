#!/usr/bin/env python3
"""Build the active Consensus Alignment analysis view and figures.

The FE panel begins on 2016-01-04.  For institution-target pairs that already
had a forecast before that date, this script reconstructs the initial lagged
forecast and pre-decision leave-one-out consensus from the immutable raw
forecast histories.  First reports remain undefined because no prior forecast
exists for that institution-target pair.
"""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import sparse, stats
from scipy.sparse.linalg import lsqr
import statsmodels.formula.api as smf


BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[1]
CONFIG_PATH = BASE / "config" / "consensus_alignment.json"
OUTPUT = BASE / "output"
FE_INPUT = ROOT / "Fixed Effects: institution, quarter and horizon/output/behavior_fe_panel_h252.csv.gz"
RAW_DIR = ROOT / "input/original/bloomberg/invidiual_comapnies"

STATES = ["low", "mid", "high"]
CELL_LEVELS = [f"{h:02d}_{state}" for h in range(1, 13) for state in STATES]
COLORS = {"low": "#2D6283", "mid": "#8A9099", "high": "#C74D4D"}
PERIOD_QUARTER = re.compile(r"^Q([1-4])-(\d{2})$")
PERIOD_YEAR = re.compile(r"^(\d{4})$")


def sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_gzip_csv(frame: pd.DataFrame, path: Path) -> None:
    frame.to_csv(path, index=False, compression={"method": "gzip", "mtime": 0}, date_format="%Y-%m-%d")


def load_config() -> dict[str, object]:
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    if config["sample"]["start_quarter"] != "2016Q1" or config["sample"]["end_quarter"] != "2021Q4":
        raise ValueError("This builder expects the confirmed 2016Q1–2021Q4 sample")
    if config["horizon_main"] != "horizon_month_21d":
        raise ValueError("This builder expects horizon_month_21d")
    return config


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
    frames: list[pd.DataFrame] = []
    paths = sorted(RAW_DIR.glob("*.csv"))
    if len(paths) != 114:
        raise ValueError(f"Expected 114 institution forecast CSVs, found {len(paths)}")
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

    # First resolve repeated vintages within a source period and event date.
    raw = raw.sort_values(
        ["company", "period", "change_date", "snapshot_date", "source_csv", "source_row"],
        kind="stable",
    )
    period_events = raw.groupby(["company", "period", "change_date"], as_index=False).tail(1).copy()
    # Q4 and annual labels can describe the same year-end target.  Preserve the
    # source convention used by the upstream canonicalization: Q labels win.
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


def load_primary_panel(config: dict[str, object]) -> tuple[pd.DataFrame, str]:
    input_hash = sha256_file(FE_INPUT)
    panel = pd.read_csv(FE_INPUT, compression="gzip", low_memory=False)
    required = {
        "date", "company", "target_id", "forecast_log", "forecast_log_lag1",
        "forecast_level_lag1", "loo_consensus_log_mean_lag1", "pre_revision_consensus_gap_log",
        "revision_event", "revision_log_panel", "horizon_fixing_days", "horizon_month_21d",
        "institution_fe_id", "time_fe_quarter_id", "horizon_month_21d_fe_id", "decision_quarter",
        "risk_set_observed", "first_report_on_panel_day", "sample_entry_with_preexisting_forecast",
        "px_close_1d_volatility_20d_lag1_fixing_day", "target_id", "target_event_type",
    }
    missing = sorted(required.difference(panel.columns))
    if missing:
        raise ValueError(f"FE panel missing columns: {missing}")
    panel["date"] = pd.to_datetime(panel["date"], errors="raise")
    panel["target_id"] = panel["target_id"].astype(str)
    panel["quarter"] = panel["date"].dt.to_period("Q").astype(str)
    keep = (
        panel["quarter"].between(config["sample"]["start_quarter"], config["sample"]["end_quarter"])
        & panel["horizon_fixing_days"].le(config["sample"]["max_horizon_fixing_days"])
        & panel["risk_set_observed"].astype(bool)
    )
    panel = panel.loc[keep].copy().reset_index(drop=True)
    key = ["date", "company", "target_id"]
    if panel.empty or panel.duplicated(key).any():
        raise ValueError("Primary FE panel is empty or has duplicate date × institution × target rows")
    if not bool(panel["revision_event"].isin([0, 1]).all()):
        raise ValueError("revision_event must be binary")
    return panel, input_hash


def recover_initial_lags(panel: pd.DataFrame, events: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int]]:
    panel = panel.copy()
    key = ["date", "company", "target_id"]
    missing_lag = panel["forecast_log_lag1"].isna()
    missing_loo = panel["loo_consensus_log_mean_lag1"].isna()
    if not missing_lag.equals(missing_loo):
        raise ValueError("Forecast and lagged LOO missingness do not coincide")
    initial_date = panel["date"].min()
    missing_initial = panel.loc[missing_lag & panel["sample_entry_with_preexisting_forecast"].astype(bool)]
    if not missing_initial.empty and not missing_initial["date"].eq(initial_date).all():
        raise ValueError("Pre-existing sample-entry gaps occur away from the panel start")

    prior_events = events.loc[events["change_date"] < initial_date].copy()
    prior_events = prior_events.sort_values(["company", "target_id", "change_date"], kind="stable")
    prior_latest = prior_events.groupby(["company", "target_id"], as_index=False).tail(1)
    prior_latest = prior_latest.rename(
        columns={"forecast_level": "recovered_forecast_level_lag1", "forecast_log": "recovered_forecast_log_lag1", "change_date": "recovered_prior_event_date"}
    )

    initial = panel.loc[panel["date"].eq(initial_date), ["date", "company", "target_id"]].merge(
        prior_latest[["company", "target_id", "recovered_forecast_level_lag1", "recovered_forecast_log_lag1", "recovered_prior_event_date"]],
        on=["company", "target_id"], how="left", validate="one_to_one",
    )
    initial["prior_available"] = initial["recovered_forecast_log_lag1"].notna()
    target_summary = initial.groupby("target_id", observed=True).agg(
        prior_n=("prior_available", "sum"),
        prior_log_sum=("recovered_forecast_log_lag1", "sum"),
    ).reset_index()
    initial = initial.merge(target_summary, on="target_id", validate="many_to_one")
    initial["recovered_loo_consensus_log_mean_lag1"] = np.where(
        initial["prior_available"] & initial["prior_n"].gt(1),
        (initial["prior_log_sum"] - initial["recovered_forecast_log_lag1"]) / (initial["prior_n"] - 1),
        np.nan,
    )

    recovery = panel[key + ["forecast_log_lag1", "loo_consensus_log_mean_lag1", "first_report_on_panel_day", "sample_entry_with_preexisting_forecast"]].copy()
    recovery = recovery.merge(
        initial[["company", "target_id", "recovered_forecast_level_lag1", "recovered_forecast_log_lag1", "recovered_loo_consensus_log_mean_lag1", "recovered_prior_event_date", "prior_n"]],
        on=["company", "target_id"], how="left", validate="many_to_one",
    )
    recoverable = (
        recovery["forecast_log_lag1"].isna()
        & recovery["sample_entry_with_preexisting_forecast"].astype(bool)
        & recovery["recovered_forecast_log_lag1"].notna()
        & recovery["recovered_loo_consensus_log_mean_lag1"].notna()
    )
    panel.loc[recoverable, "forecast_level_lag1"] = recovery.loc[recoverable, "recovered_forecast_level_lag1"].to_numpy()
    panel.loc[recoverable, "forecast_log_lag1"] = recovery.loc[recoverable, "recovered_forecast_log_lag1"].to_numpy()
    panel.loc[recoverable, "loo_consensus_log_mean_lag1"] = recovery.loc[recoverable, "recovered_loo_consensus_log_mean_lag1"].to_numpy()
    panel.loc[recoverable, "pre_revision_consensus_gap_log"] = (
        panel.loc[recoverable, "forecast_log_lag1"] - panel.loc[recoverable, "loo_consensus_log_mean_lag1"]
    )
    panel["lag_recovered_from_warmup"] = recoverable.astype("int8")
    panel["lag_recovery_reason"] = np.select(
        [panel["lag_recovered_from_warmup"].eq(1), panel["forecast_log_lag1"].notna(), panel["first_report_on_panel_day"].astype(bool)],
        ["warmup_recovered", "available_in_panel", "first_report_no_prior_forecast"],
        default="unresolved_missing_lag",
    )

    recovery["recovered"] = recoverable.astype("int8")
    recovery["reason"] = panel["lag_recovery_reason"].to_numpy()
    recovery["post_recovery_forecast_log_lag1"] = panel["forecast_log_lag1"].to_numpy()
    recovery["post_recovery_loo_consensus_log_mean_lag1"] = panel["loo_consensus_log_mean_lag1"].to_numpy()
    recovery["post_recovery_gap_log"] = panel["pre_revision_consensus_gap_log"].to_numpy()

    before_missing = int(missing_lag.sum())
    recovered_count = int(recoverable.sum())
    first_report_count = int((panel["lag_recovery_reason"] == "first_report_no_prior_forecast").sum())
    remaining_missing = int(panel["pre_revision_consensus_gap_log"].isna().sum())
    if (before_missing, recovered_count, first_report_count, remaining_missing) != (908, 239, 669, 669):
        raise ValueError(
            f"Unexpected lag recovery counts: before={before_missing}, recovered={recovered_count}, "
            f"first_reports={first_report_count}, remaining={remaining_missing}"
        )
    return panel, recovery, {
        "missing_before_recovery": before_missing,
        "warmup_recovered": recovered_count,
        "first_report_structural_missing": first_report_count,
        "remaining_gap_missing": remaining_missing,
    }


def add_alignment_variables(panel: pd.DataFrame, config: dict[str, object]) -> tuple[pd.DataFrame, float, float]:
    panel = panel.copy()
    panel["g_100bp"] = 100.0 * (panel["forecast_log_lag1"] - panel["loo_consensus_log_mean_lag1"])
    panel["consensus_gap_lag1_bp"] = 10_000.0 * panel["pre_revision_consensus_gap_log"]
    panel["downward"] = ((panel["revision_event"].eq(1)) & (panel["forecast_log"] < panel["forecast_log_lag1"])).astype("int8")
    panel["upward"] = ((panel["revision_event"].eq(1)) & (panel["forecast_log"] > panel["forecast_log_lag1"])).astype("int8")
    panel["quarter"] = panel["date"].dt.to_period("Q").astype(str)
    vol_col = config["volatility_source"]
    date_vol = panel[["date", vol_col]].drop_duplicates("date")
    if date_vol.groupby("date", observed=True)[vol_col].nunique(dropna=False).gt(1).any():
        raise ValueError("Volatility is not unique at the observation-date level")
    valid_vol = date_vol[vol_col].dropna()
    q25, q75 = valid_vol.quantile(config["volatility_state_quantiles"])
    panel["volatility_state_tminus1"] = np.select(
        [panel[vol_col].le(q25), panel[vol_col].gt(q75)], ["low", "high"], default="mid",
    )
    panel.loc[panel[vol_col].isna(), "volatility_state_tminus1"] = np.nan
    panel["horizon_state"] = panel["horizon_month_21d"].astype(int).map(lambda h: f"{h:02d}") + "_" + panel["volatility_state_tminus1"].astype("object")
    panel.loc[panel["volatility_state_tminus1"].isna(), "horizon_state"] = np.nan
    return panel, float(q25), float(q75)


def fit_quarters(frame: pd.DataFrame, direction: str, tolerance: float) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for quarter, cell in frame.groupby("quarter", sort=True, observed=True):
        formula = f"{direction} ~ g_100bp + C(company) + C(horizon_month_21d)"
        fit = smf.ols(formula, data=cell).fit()
        if fit.model.rank != fit.model.exog.shape[1]:
            raise ValueError(f"Rank-deficient quarterly design in {quarter}")
        clustered = fit.get_robustcov_results(cov_type="cluster", groups=cell["date"], use_correction=True, df_correction=True, use_t=True)
        term = fit.model.exog_names.index("g_100bp")
        beta = float(np.asarray(clustered.params)[term])
        se = float(np.asarray(clustered.bse)[term])
        clusters = int(cell["date"].nunique())
        critical = float(stats.t.ppf(0.975, clusters - 1))
        if not np.isfinite([beta, se]).all() or se <= 0:
            raise ValueError(f"Invalid quarterly estimate in {quarter}")
        rows.append({
            "quarter": str(quarter), "beta": beta, "clustered_se": se,
            "ci95_lower": beta - critical * se, "ci95_upper": beta + critical * se,
            "effect_pp_per_100bp": 100.0 * beta, "se_pp_per_100bp": 100.0 * se,
            "ci95_lower_pp": 100.0 * (beta - critical * se), "ci95_upper_pp": 100.0 * (beta + critical * se),
            "observations": int(len(cell)), "outcome_events": int(cell[direction].sum()),
            "fixing_date_clusters": clusters, "institutions": int(cell.company.nunique()),
            "horizons": int(cell.horizon_month_21d.nunique()), "design_rank": int(fit.model.rank),
            "critical_value": critical, "p_value": float(np.asarray(clustered.pvalues)[term]),
        })
    result = pd.DataFrame(rows)
    if len(result) != 24:
        raise ValueError(f"Expected 24 quarterly estimates, found {len(result)}")
    return result


def sparse_dummies(values: pd.Series, levels: list[str]) -> sparse.csr_matrix:
    codes = pd.Categorical(values.astype(str), categories=levels).codes
    if (codes < 0).any():
        raise ValueError("Design contains an unrecognized categorical level")
    n = len(values)
    return sparse.csr_matrix((np.ones(n), (np.arange(n), codes)), shape=(n, len(levels)))


def fit_horizon_state(frame: pd.DataFrame, direction: str, tolerance: float) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, object]]:
    data = frame.loc[frame["horizon_state"].notna()].copy()
    if set(data["horizon_state"].astype(str)) != set(CELL_LEVELS):
        missing = sorted(set(CELL_LEVELS).difference(set(data["horizon_state"].astype(str))))
        raise ValueError(f"Horizon-state grid is incomplete: {missing}")
    data["horizon_state"] = data["horizon_state"].astype(str)
    companies = sorted(data["company"].astype(str).unique())
    quarters = sorted(data["quarter"].astype(str).unique())
    n = len(data)
    company_x = sparse_dummies(data["company"], companies)
    quarter_x = sparse_dummies(data["quarter"], quarters)
    cell_x = sparse_dummies(data["horizon_state"], CELL_LEVELS)
    interactions = cell_x.multiply(data["g_100bp"].to_numpy(float)[:, None]).tocsr()
    pieces = [sparse.csr_matrix(np.ones((n, 1))), company_x[:, 1:], quarter_x[:, 1:], cell_x[:, 1:], interactions]
    terms = ["Intercept"]
    terms.extend(f"company[{x}]" for x in companies[1:])
    terms.extend(f"quarter[{x}]" for x in quarters[1:])
    terms.extend(f"horizon_state[{x}]" for x in CELL_LEVELS[1:])
    interaction_start = len(terms)
    terms.extend(f"g_100bp[{x}]" for x in CELL_LEVELS)
    design = sparse.hstack(pieces, format="csr")
    y = data[direction].to_numpy(float)
    fit = lsqr(design, y, atol=1e-13, btol=1e-13, iter_lim=10000)
    if fit[1] not in (1, 2):
        raise ValueError(f"Horizon-state LSQR did not converge: {fit[1]}")
    beta = fit[0]
    residual = y - design @ beta
    gram = (design.T @ design).toarray()
    rank = int(np.linalg.matrix_rank(gram))
    if rank != design.shape[1]:
        raise ValueError("Horizon-state design is rank deficient")
    score_error = np.max(np.abs(np.asarray(design.T @ residual).ravel()))
    if score_error > max(1e-6, tolerance * 10000):
        raise ValueError(f"Horizon-state OLS score check failed: {score_error}")
    date_codes, dates = pd.factorize(data["date"], sort=True)
    clusters = len(dates)
    cluster_matrix = sparse.csr_matrix((np.ones(n), (date_codes, np.arange(n))), shape=(clusters, n))
    cluster_scores = (cluster_matrix @ design.multiply(residual[:, None])).toarray()
    bread = np.linalg.inv(gram)
    meat = cluster_scores.T @ cluster_scores
    covariance = bread @ meat @ bread * (clusters / (clusters - 1)) * ((n - 1) / (n - design.shape[1]))
    standard_errors = np.sqrt(np.diag(covariance))
    critical = float(stats.t.ppf(0.975, clusters - 1))
    if not np.isfinite(beta).all() or not np.isfinite(standard_errors).all():
        raise ValueError("Non-finite horizon-state estimates")

    rows: list[dict[str, object]] = []
    for j, cell in enumerate(CELL_LEVELS):
        sub = data[data["horizon_state"].eq(cell)]
        idx = interaction_start + j
        h, state = cell.split("_")
        rows.append({
            "outcome": f"revision_{direction}", "horizon_month_21d": int(h), "volatility_state_tminus1": state,
            "beta": float(beta[idx]), "clustered_se": float(standard_errors[idx]),
            "ci95_lower": float(beta[idx] - critical * standard_errors[idx]),
            "ci95_upper": float(beta[idx] + critical * standard_errors[idx]),
            "effect_pp_per_100bp": float(100 * beta[idx]), "se_pp_per_100bp": float(100 * standard_errors[idx]),
            "ci95_lower_pp": float(100 * (beta[idx] - critical * standard_errors[idx])),
            "ci95_upper_pp": float(100 * (beta[idx] + critical * standard_errors[idx])),
            "observations": int(len(sub)), "outcome_events": int(sub[direction].sum()),
            "fixing_date_clusters": int(sub.date.nunique()), "institutions": int(sub.company.nunique()),
            "target_dates": int(sub.target_id.nunique()), "pooled_clusters": clusters,
            "pooled_observations": n, "design_rank": rank, "critical_value": critical,
        })
    coefficients = pd.DataFrame({"term": terms, "coefficient": beta, "clustered_se": standard_errors})
    covariance_frame = pd.DataFrame(covariance, index=terms, columns=terms)
    metadata = {
        "formula": f"{direction} = intercept + institution FE + decision-quarter FE + horizon-state FE + cell-specific g_100bp slopes",
        "observations": n, "clusters": clusters, "design_columns": int(design.shape[1]), "design_rank": rank,
        "max_abs_ols_score": float(score_error), "critical_value": critical,
        "inference": "pointwise 95% fixing-date clustered CR1 with t(G-1)",
    }
    return pd.DataFrame(rows), coefficients, covariance_frame, metadata


def plot_quarter(result: pd.DataFrame, direction: str) -> None:
    fig, ax = plt.subplots(figsize=(12, 7.25), dpi=200)
    x = np.arange(len(result))
    ax.fill_between(x, result["ci95_lower"], result["ci95_upper"], color="#A5A8AD", alpha=0.45, label="95% confidence interval")
    ax.plot(x, result["beta"], color="#20252B", lw=1.8, marker="o", ms=3, label="Signed-gap coefficient")
    ax.axhline(0, color="#73808D", lw=0.8, ls="--")
    ticks = list(range(0, 24, 2))
    ax.set_xticks(ticks, result["quarter"].iloc[ticks], rotation=45, ha="right")
    ax.set_xlabel("Decision quarter")
    ax.set_ylabel("Probability change per 100 bp signed consensus gap")
    ax.grid(axis="y", alpha=0.25)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper left")
    title = "Downward" if direction == "downward" else "Upward"
    fig.suptitle(f"Consensus Gap and {title} Revision across Quarters", x=0.08, y=0.97, ha="left", fontsize=19, fontweight="bold", color="#17365D")
    fig.text(0.08, 0.025, "Separate quarterly LPMs; institution and 21-fixing-day horizon FE.\n"
             "g = old log forecast minus pre-decision leave-one-out consensus, in 100 bp units.\n"
             "Nonrevisions are coded zero. Pointwise 95% fixing-date-clustered intervals; slope only.", fontsize=9, color="#596579")
    fig.subplots_adjust(left=0.11, right=0.97, bottom=0.28, top=0.87)
    for ext in ["png", "pdf"]:
        fig.savefig(OUTPUT / f"consensus_{direction}_effect_across_quarters_h252.{ext}", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def plot_horizon(result: pd.DataFrame, direction: str) -> None:
    fig, ax = plt.subplots(figsize=(12, 7.25), dpi=200)
    for state, marker in zip(STATES, ["o", "s", "^"]):
        subset = result[result["volatility_state_tminus1"].eq(state)].sort_values("horizon_month_21d")
        if len(subset) != 12:
            raise ValueError(f"Expected 12 horizon bins for {state}")
        x = subset["horizon_month_21d"].to_numpy()
        ax.fill_between(x, subset["ci95_lower"], subset["ci95_upper"], color=COLORS[state], alpha=0.13)
        ax.plot(x, subset["beta"], color=COLORS[state], marker=marker, ms=5, lw=1.7, label={"low": "Low (bottom 25%)", "mid": "Mid (middle 50%)", "high": "High (top 25%)"}[state])
    ax.axhline(0, color="#63717F", ls="--", lw=0.8)
    ax.set_xlim(12.35, 0.65)
    ax.set_xticks(range(12, 0, -1))
    ax.set_xlabel("Horizon (21 fixing-day months)")
    ax.set_ylabel("Probability change per 100 bp signed consensus gap")
    ax.grid(axis="y", alpha=0.25)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper left")
    title = "Downward" if direction == "downward" else "Upward"
    fig.suptitle(f"Consensus Gap and {title} Revision by Horizon and FX State", x=0.08, y=0.97, ha="left", fontsize=18, fontweight="bold", color="#17365D")
    fig.text(0.08, 0.025, "Pooled institution, decision-quarter and horizon-state FE; each cell has its own signed-gap slope.\n"
             "States use observation-date lagged-volatility q25/q75 cutoffs. Pointwise 95% fixing-date-clustered intervals.\n"
             "Lines show slopes only; descriptive associations.", fontsize=9, color="#596579")
    fig.subplots_adjust(left=0.11, right=0.97, bottom=0.25, top=0.88)
    for ext in ["png", "pdf"]:
        fig.savefig(OUTPUT / f"consensus_gap_effect_{direction}_by_horizon_volatility_h252.{ext}", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def update_manifest(paths: list[tuple[Path, str]]) -> None:
    manifest_path = BASE / "SOURCE_MANIFEST.csv"
    rows = []
    for path, role in paths:
        rows.append({"path": str(path.relative_to(ROOT)), "sha256": sha256_file(path), "role": role})
    pd.DataFrame(rows).sort_values("path").to_csv(manifest_path, index=False)


def main() -> None:
    config = load_config()
    panel, input_hash = load_primary_panel(config)
    events = load_canonical_events()
    panel, recovery, recovery_counts = recover_initial_lags(panel, events)
    panel, q25, q75 = add_alignment_variables(panel, config)
    complete = panel.loc[panel["pre_revision_consensus_gap_log"].notna()].copy()
    if complete.empty or complete["revision_event"].sum() <= 0:
        raise ValueError("Consensus alignment sample is empty or has no revisions")
    if complete.loc[complete["revision_event"].eq(1), "g_100bp"].isna().any():
        raise ValueError("A revision row has a missing signed gap")
    if bool(complete["upward"].add(complete["downward"]).ne(complete["revision_event"]).any()):
        raise ValueError("Upward and downward outcomes do not partition revisions")

    OUTPUT.mkdir(parents=True, exist_ok=True)
    write_gzip_csv(panel, OUTPUT / "consensus_alignment_panel_h252.csv.gz")
    write_gzip_csv(complete, OUTPUT / "consensus_alignment_risk_set_h252.csv.gz")
    recovery.to_csv(OUTPUT / "consensus_alignment_recovery_audit.csv", index=False, date_format="%Y-%m-%d")

    quarter_results: dict[str, pd.DataFrame] = {}
    for direction in ["downward", "upward"]:
        result = fit_quarters(complete, direction, config["validation_tolerance"])
        quarter_results[direction] = result
        result.to_csv(OUTPUT / f"consensus_{direction}_effect_across_quarters_h252.csv", index=False)
        plot_quarter(result, direction)

    horizon_results: dict[str, pd.DataFrame] = {}
    horizon_meta: dict[str, object] = {}
    for direction in ["downward", "upward"]:
        result, coefficients, covariance, meta = fit_horizon_state(complete, direction, config["validation_tolerance"])
        horizon_results[direction] = result
        horizon_meta[direction] = meta
        result.to_csv(OUTPUT / f"consensus_gap_effect_{direction}_by_horizon_volatility_h252.csv", index=False)
        coefficients.to_csv(OUTPUT / f"consensus_{direction}_horizon_coefficients.csv", index=False)
        covariance.to_csv(OUTPUT / f"consensus_{direction}_horizon_covariance.csv")
        plot_horizon(result, direction)

    raw_files = sorted(RAW_DIR.glob("*.csv"))
    raw_hash_records = [(str(path.relative_to(ROOT)), sha256_file(path)) for path in raw_files]
    raw_bundle = sha256()
    for relative, digest in raw_hash_records:
        raw_bundle.update(f"{relative}\t{digest}\n".encode())
    metadata = {
        "spec_id": config["spec_id"],
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "command": f"python3 {Path(__file__).relative_to(ROOT)}",
        "python_version": sys.version,
        "platform": platform.platform(),
        "packages": {"numpy": np.__version__, "pandas": pd.__version__, "matplotlib": matplotlib.__version__},
        "input": {
            "fe_panel": str(FE_INPUT.relative_to(ROOT)), "fe_panel_sha256": input_hash,
            "raw_forecast_dir": str(RAW_DIR.relative_to(ROOT)), "raw_forecast_csv_count": len(raw_hash_records),
            "raw_forecast_bundle_sha256": raw_bundle.hexdigest(),
        },
        "sample": {
            "rows_before_recovery": int(len(panel)), "rows_complete_gap": int(len(complete)),
            "revisions": int(complete["revision_event"].sum()), "downward_revisions": int(complete["downward"].sum()),
            "upward_revisions": int(complete["upward"].sum()), "institutions": int(complete.company.nunique()),
            "targets": int(complete.target_id.nunique()), "dates": int(complete.date.nunique()),
            "date_min": str(complete.date.min().date()), "date_max": str(complete.date.max().date()),
        },
        "recovery": recovery_counts,
        "volatility_state": {"source": config["volatility_source"], "q25": q25, "q75": q75, "unique_dates": int(panel.date.nunique())},
        "models": {"quarter": {direction: {"quarters": int(len(result)), "observations": int(result.observations.sum())} for direction, result in quarter_results.items()}, "horizon_state": horizon_meta},
        "fixed_effects": {"institution": "company / institution_fe_id", "time": "decision_quarter / time_fe_quarter_id", "horizon": "horizon_month_21d / horizon_month_21d_fe_id", "target": None},
        "validation": {
            "fe_input_hash_unchanged_after_build": sha256_file(FE_INPUT) == input_hash,
            "key_unique": not complete.duplicated(["date", "company", "target_id"]).any(),
            "recovered_rows_have_lagged_gap": bool(complete.loc[complete["lag_recovered_from_warmup"].eq(1), "g_100bp"].notna().all()),
            "first_reports_excluded_from_complete_gap_sample": int(complete["first_report_on_panel_day"].astype(bool).sum()) == 0,
            "all_36_horizon_state_cells": bool(set(complete.loc[complete["horizon_state"].notna(), "horizon_state"]) == set(CELL_LEVELS)),
        },
        "code_sha256": sha256_file(Path(__file__)),
        "config_sha256": sha256_file(CONFIG_PATH),
    }
    (OUTPUT / "consensus_alignment_metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    update_manifest([
        (CONFIG_PATH, "config"), (Path(__file__), "code"),
        (BASE / "README.md", "docs"), (BASE / "docs" / "build_consensus_alignment.md", "docs"),
        (FE_INPUT, "input"), (OUTPUT / "consensus_alignment_panel_h252.csv.gz", "derived"),
        (OUTPUT / "consensus_alignment_risk_set_h252.csv.gz", "derived"), (OUTPUT / "consensus_alignment_recovery_audit.csv", "diagnostic"),
        (OUTPUT / "consensus_alignment_metadata.json", "diagnostic"),
    ] + [(path, "raw_input") for path in sorted(RAW_DIR.glob("*.csv"))])
    print(json.dumps(metadata, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
