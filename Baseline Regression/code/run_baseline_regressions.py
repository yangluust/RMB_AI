#!/usr/bin/env python3
"""Run the three active-project baseline regressions.

The script is shared by the three model folders. It joins the active FE view
to the active strict cumulative Fixing Deviation view, reconstructs the
matched reset-window market return, absorbs institution/quarter/horizon FE,
and computes date-clustered CR1 inference. No legacy data or code is read.
"""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
import platform
import sys

import numpy as np
import pandas as pd


BASE = Path(__file__).resolve().parents[1]
PROJECT = BASE.parent
COMMON_CONFIG = BASE / "config" / "baseline_common.json"


def digest(path: Path) -> str:
    h = sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def betacf(a: float, b: float, x: float) -> float:
    """Continued fraction for the regularized incomplete beta function."""
    max_iter, eps, fpmin = 300, 3.0e-14, 1.0e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = max(abs(d), fpmin) if d == 0 else d
    d = 1.0 / d
    h = d
    for m in range(1, max_iter + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = max(abs(d), fpmin) if d == 0 else d
        c = 1.0 + aa / c
        c = max(abs(c), fpmin) if c == 0 else c
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = max(abs(d), fpmin) if d == 0 else d
        c = 1.0 + aa / c
        c = max(abs(c), fpmin) if c == 0 else c
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def regularized_beta(a: float, b: float, x: float) -> float:
    if not 0.0 <= x <= 1.0:
        raise ValueError(f"Beta argument outside [0,1]: {x}")
    if x == 0.0 or x == 1.0:
        return x
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                     + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1.0) / (a + b + 2.0):
        return front * betacf(a, b, x) / a
    return 1.0 - front * betacf(b, a, 1.0 - x) / b


def t_two_sided_p(t_value: float, df: int) -> float:
    t_abs = abs(float(t_value))
    if not np.isfinite(t_abs):
        return 0.0
    x = df / (df + t_abs * t_abs)
    return float(regularized_beta(df / 2.0, 0.5, x))


def t_critical_975(df: int) -> float:
    lo, hi = 0.0, 20.0
    for _ in range(80):
        mid = (lo + hi) / 2.0
        if t_two_sided_p(mid, df) > 0.05:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def group_demean(values: np.ndarray, codes: np.ndarray, level_count: int) -> np.ndarray:
    totals = np.zeros((level_count, values.shape[1]), dtype=float)
    counts = np.bincount(codes, minlength=level_count).astype(float)
    np.add.at(totals, codes, values)
    return values - totals[codes] / counts[codes, None]


def absorb(values: np.ndarray, groups: list[tuple[np.ndarray, int]], tolerance: float) -> tuple[np.ndarray, int, float]:
    transformed = values.astype(float, copy=True)
    max_mean = float("inf")
    for iteration in range(1, 10000):
        before = transformed.copy()
        for codes, levels in groups:
            transformed = group_demean(transformed, codes, levels)
        delta = np.max(np.abs(transformed - before))
        max_mean = 0.0
        for codes, levels in groups:
            means = group_demean(transformed, codes, levels) - transformed
            max_mean = max(max_mean, float(np.max(np.abs(means))))
        if max_mean <= tolerance and delta <= tolerance:
            return transformed, iteration, max_mean
    raise ValueError("Fixed-effect absorption did not converge")


def self_test(tolerance: float, seed: int) -> None:
    rng = np.random.default_rng(seed)
    n = 240
    g1 = np.repeat(np.arange(12), 20)
    g2 = np.tile(np.repeat(np.arange(8), 5), 6)
    x = rng.normal(size=(n, 3))
    y = 0.7 * x[:, 0] - 0.4 * x[:, 1] + 0.2 * x[:, 2]
    values, _, _ = absorb(np.column_stack([y, x]), [(g1, 12), (g2, 8)], tolerance)
    direct = np.column_stack([np.ones(n), pd.get_dummies(g1, drop_first=True).to_numpy(dtype=float), pd.get_dummies(g2, drop_first=True).to_numpy(dtype=float), x])
    direct_beta = np.linalg.lstsq(direct, y, rcond=None)[0]
    within_beta = np.linalg.lstsq(values[:, 1:], values[:, 0], rcond=None)[0]
    if not np.allclose(within_beta, direct_beta[-3:], atol=1e-8, rtol=1e-8):
        raise AssertionError("FE absorption self-test disagrees with direct dummy OLS")


def interval_sum(panel: pd.DataFrame, value_column: str) -> np.ndarray:
    fixing = panel[["fixing_day_index", "date", value_column]].drop_duplicates("fixing_day_index").sort_values("fixing_day_index")
    if not np.array_equal(fixing.fixing_day_index.to_numpy(int), np.arange(len(fixing))):
        raise ValueError("fixing_day_index is not contiguous")
    if fixing.date.duplicated().any():
        raise ValueError("A fixing index maps to multiple dates")
    values = fixing[value_column].to_numpy(float)
    if not np.isfinite(values).all():
        raise ValueError(f"Market return column has missing fixing-day values: {value_column}")
    prefix = np.r_[0.0, np.cumsum(values)]
    current = panel.fixing_day_index.to_numpy(int)
    reset = panel.previous_forecast_reset_fixing_day_index.to_numpy(float)
    has_reset = np.isfinite(reset)
    reset_i = np.where(has_reset, reset, 0).astype(int)
    endpoint = current - 1
    out = np.full(len(panel), np.nan)
    valid = has_reset & (endpoint >= reset_i)
    out[valid] = prefix[endpoint[valid] + 1] - prefix[reset_i[valid] + 1]
    return out


def load_and_prepare(config: dict[str, object]) -> tuple[pd.DataFrame, dict[str, object], list[Path]]:
    sys.path.insert(0, str(PROJECT / 'report/code'))
    from artifact_identity import current_path
    panel_path = current_path(PROJECT / str(config["input_panel"]))
    z_path = current_path(PROJECT / str(config["input_z_panel"]))
    panel_cols = [
        "date", "company", "target_id", "fixing_day_index", "horizon_fixing_days",
        "horizon_month_21d", "decision_quarter", "risk_set_observed", "revision_event",
        "revision_log_panel", "px_close_1d_volatility_20d_lag1_fixing_day",
        "px_close_1d_log_change", "previous_forecast_reset_fixing_day_index",
        "institution_fe_id", "time_fe_quarter_id", "horizon_month_21d_fe_id",
    ]
    z_cols = ["date", "company", "target_id", str(config["z_column_bp"])]
    panel = pd.read_csv(panel_path, usecols=panel_cols, compression="gzip", low_memory=False)
    z = pd.read_csv(z_path, usecols=z_cols, compression="gzip", low_memory=False)
    for frame in (panel, z):
        frame["date"] = pd.to_datetime(frame["date"], errors="raise")
    key = ["date", "company", "target_id"]
    if panel.duplicated(key).any() or z.duplicated(key).any():
        raise ValueError("Analysis input key is not unique")
    data = panel.merge(z, on=key, how="left", validate="one_to_one", suffixes=("", "_z"))
    if data[str(config["z_column_bp"])].isna().all():
        raise ValueError("No strict Z values matched the FE panel")
    data["quarter"] = data["date"].dt.to_period("Q").astype(str)
    if not data["quarter"].equals(data["decision_quarter"]):
        raise ValueError("decision_quarter does not equal quarter derived from date")
    keep = data["quarter"].between(config["sample"]["start_quarter"], config["sample"]["end_quarter"])
    keep &= data["horizon_fixing_days"].le(int(config["sample"]["max_horizon_fixing_days"]))
    if bool(config["sample"]["require_risk_set_observed"]):
        keep &= data["risk_set_observed"].astype(bool)
    data = data.loc[keep].copy()
    data["revision_event"] = data["revision_event"].astype(int)
    if not data["revision_event"].isin([0, 1]).all():
        raise ValueError("revision_event must be binary")
    for col in ["institution_fe_id", "time_fe_quarter_id", "horizon_month_21d_fe_id"]:
        if data.groupby(col, observed=True)[col].size().empty:
            raise ValueError(f"Missing FE identifier: {col}")
    for field in ["company", "decision_quarter", "horizon_month_21d"]:
        if data.groupby(field, observed=True)[field].size().empty:
            raise ValueError(f"Missing FE field: {field}")

    data["market_return_log_tm1"] = interval_sum(data, str(config["market_return_column"]))
    data["z_100bp_signed"] = data[str(config["z_column_bp"])] / float(config["scales"]["bp_per_100bp_unit"])
    data["z_100bp_abs"] = data["z_100bp_signed"].abs()
    data["market_return_100bp_signed"] = data["market_return_log_tm1"] * float(config["scales"]["bp_per_log_unit"]) / float(config["scales"]["bp_per_100bp_unit"])
    data["market_return_100bp_abs"] = data["market_return_100bp_signed"].abs()
    vol_bp = data[str(config["volatility_column"])] * float(config["scales"]["bp_per_log_unit"])
    date_vol = data[["date"]].assign(volatility_bp=vol_bp).drop_duplicates("date")
    valid_vol = date_vol.volatility_bp.dropna()
    vol_mean = float(valid_vol.mean())
    vol_sd = float(valid_vol.std(ddof=int(config["scales"]["volatility_standardization_ddof"])))
    if not np.isfinite(vol_sd) or vol_sd <= 0:
        raise ValueError("Volatility standard deviation is invalid")
    data["volatility_bp"] = vol_bp
    data["volatility_z"] = (vol_bp - vol_mean) / vol_sd
    data["revision_bp"] = data["revision_log_panel"] * float(config["scales"]["bp_per_log_unit"])
    data["absolute_revision_bp"] = data["revision_bp"].abs()
    data["z_signed_x_volatility"] = data["z_100bp_signed"] * data["volatility_z"]
    data["z_abs_x_volatility"] = data["z_100bp_abs"] * data["volatility_z"]
    settings = {"volatility_mean_bp": vol_mean, "volatility_sd_bp": vol_sd, "panel_rows_after_sample": int(len(data)), "revision_events_after_sample": int(data.revision_event.sum())}
    return data, settings, [panel_path, z_path]


def fit_model(data: pd.DataFrame, model_name: str, config: dict[str, object], tolerance: float) -> tuple[pd.DataFrame, dict[str, object], pd.DataFrame]:
    model = config["models"][model_name]
    if model_name == "revision_probability":
        outcome, sample = "revision_event", data.copy()
        z_col, market_col = "z_100bp_abs", "market_return_100bp_abs"
        interaction = "z_abs_x_volatility"
    elif model_name == "signed_revision":
        outcome, sample = "revision_bp", data.loc[data.revision_event.eq(1)].copy()
        z_col, market_col = "z_100bp_signed", "market_return_100bp_signed"
        interaction = "z_signed_x_volatility"
    elif model_name == "absolute_revision_size":
        outcome, sample = "absolute_revision_bp", data.loc[data.revision_event.eq(1)].copy()
        z_col, market_col = "z_100bp_abs", "market_return_100bp_abs"
        interaction = "z_abs_x_volatility"
    else:
        raise ValueError(f"Unknown model: {model_name}")
    terms = [z_col, "volatility_z", interaction, market_col]
    required = ["date", "company", "decision_quarter", "horizon_month_21d", outcome, *terms]
    sample = sample.dropna(subset=required).copy()
    if sample.empty:
        raise ValueError(f"{model_name}: complete-case sample is empty")
    groups: list[tuple[np.ndarray, int]] = []
    level_counts: dict[str, int] = {}
    for field in config["fixed_effects"]:
        codes, levels = pd.factorize(sample[field].astype(str), sort=True)
        if (codes < 0).any():
            raise ValueError(f"Missing fixed-effect level: {field}")
        groups.append((codes.astype(np.int64), int(levels.size)))
        level_counts[field] = int(levels.size)
    cluster_codes, clusters = pd.factorize(sample[config["cluster_column"]], sort=True)
    values = sample[[outcome, *terms]].to_numpy(float)
    transformed, iterations, max_mean = absorb(values, groups, tolerance)
    y, x = transformed[:, 0], transformed[:, 1:]
    xtx = x.T @ x
    rank = int(np.linalg.matrix_rank(xtx, tol=tolerance))
    if rank != x.shape[1]:
        raise ValueError(f"{model_name}: transformed regressor matrix is rank deficient")
    inv = np.linalg.inv(xtx)
    beta = inv @ (x.T @ y)
    residual = y - x @ beta
    cluster_scores = np.zeros((int(clusters.size), x.shape[1]))
    np.add.at(cluster_scores, cluster_codes, x * residual[:, None])
    meat = cluster_scores.T @ cluster_scores
    n, k, g = len(sample), x.shape[1], int(clusters.size)
    absorbed_params = sum(level_counts[field] - 1 for field in config["fixed_effects"])
    params = k + absorbed_params
    if g <= 1 or n <= params:
        raise ValueError(f"{model_name}: invalid CR1 degrees of freedom")
    correction = (g / (g - 1.0)) * ((n - 1.0) / (n - params))
    covariance = correction * inv @ meat @ inv
    se = np.sqrt(np.maximum(np.diag(covariance), 0.0))
    t_stat = beta / se
    df = g - 1
    critical = t_critical_975(df)
    coef = pd.DataFrame({
        "term": terms, "estimate": beta, "clustered_standard_error": se,
        "t_statistic": t_stat, "p_value": [t_two_sided_p(v, df) for v in t_stat],
        "ci95_lower": beta - critical * se, "ci95_upper": beta + critical * se,
    })
    within_tss = float(y @ y)
    diagnostics = {
        "model": model_name, "outcome": outcome, "sample_condition": model["sample_condition"],
        "observations": n, "fixing_date_clusters": g,
        "institutions": level_counts["company"], "quarters": level_counts["decision_quarter"],
        "horizon_bins": level_counts["horizon_month_21d"], "design_rank": rank,
        "regressors": terms, "fixed_effects": config["fixed_effects"], "target_fixed_effect": None,
        "cluster": config["cluster_column"], "within_r_squared": float(1.0 - (residual @ residual) / within_tss) if within_tss else None,
        "dependent_mean": float(sample[outcome].mean()), "fe_absorption_iterations": iterations,
        "max_abs_residualized_fe_mean": max_mean, "cr1_correction": correction,
        "reference_degrees_of_freedom": df, "critical_value_95": critical,
        "score_max_abs": float(np.max(np.abs(x.T @ residual))),
        "condition_number_xtx": float(np.linalg.cond(xtx)),
    }
    sample_out = sample[["date", "company", "target_id", "decision_quarter", "horizon_month_21d", "revision_event", outcome, *terms]].copy()
    return coef, diagnostics, sample_out


def write_findings(folder: Path, model_name: str, coef: pd.DataFrame, diag: dict[str, object]) -> None:
    labels = {"revision_probability": "Revision probability", "signed_revision": "Signed revision", "absolute_revision_size": "Absolute revision size"}
    rows = "\n".join(f"| {r.term} | {r.estimate:.6f} | {r.clustered_standard_error:.6f} | {r.p_value:.4g} |" for _, r in coef.iterrows())
    note = "signed Z and signed market return" if model_name == "signed_revision" else "absolute Z and absolute market return"
    version_label = diag.get("fd_version_label", "FD version selected by the recorded configuration")
    text = f"""# {labels[model_name]} baseline regression — {version_label}

This active-project baseline uses the selected market-residual cumulative Fixing Deviation exposure. The FD version is {version_label}. The model uses {note}, lagged 20-fixing-day close volatility standardized over unique observation dates, institution fixed effects, observation-quarter fixed effects, and 21-fixing-day horizon fixed effects. Target fixed effects are omitted by specification.

## Specification

\\[
Y = \\beta_1 X + \\beta_2 V + \\beta_3(XV) + \\beta_4 R + \\alpha_i + \\lambda_q + \\eta_h + \\varepsilon.
\\]

The sample is 2016Q1–2021Q4 with `horizon_fixing_days <= 252` and observed risk sets. The selected Z intervals must be complete; no missing residual is zero-filled. The in-sample filled version uses ex-post information in each initial training window. Standard errors use fixing-date clustered CR1 covariance with t({diag['reference_degrees_of_freedom']}) reference degrees of freedom.

## Results

| Variable | Estimate | Clustered SE | p-value |
|---|---:|---:|---:|
{rows}

- Observations: {diag['observations']:,}
- Fixing-date clusters: {diag['fixing_date_clusters']:,}
- Institutions: {diag['institutions']:,}
- Decision quarters: {diag['quarters']:,}
- Horizon bins: {diag['horizon_bins']:,}
- Within R-squared: {diag['within_r_squared']:.6f}

These are conditional associations. The selected Fixing Deviation is a researcher-constructed proxy and is not an identified causal policy shock.
"""
    (folder / "findings_CN.md").write_text(text, encoding="utf-8")


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 code/run_baseline_regressions.py MODEL_FOLDER")
    model_folder = BASE / sys.argv[1]
    model_config_path = model_folder / "config" / "model.json"
    if not model_config_path.is_file():
        raise FileNotFoundError(model_config_path)
    config = json.loads(COMMON_CONFIG.read_text())
    model_config = json.loads(model_config_path.read_text())
    model_name = model_config["model_name"]
    self_test(float(config["validation"]["tolerance"]), int(config["validation"]["self_test_seed"]))
    data, settings, inputs = load_and_prepare(config)
    coef, diagnostics, sample = fit_model(data, model_name, config, float(config["validation"]["tolerance"]))
    output = model_folder / "output"
    output.mkdir(parents=True, exist_ok=True)
    coef.to_csv(output / "coefficients.csv", index=False)
    sample.to_csv(output / "complete_case_sample.csv.gz", index=False, compression={"method": "gzip", "mtime": 0}, date_format="%Y-%m-%d")
    diagnostics.update({
        "generated_at_utc": datetime.now(timezone.utc).isoformat(), "command": f"python3 code/run_baseline_regressions.py '{model_folder.name}'",
        "python_version": sys.version, "platform": platform.platform(), "spec_id": config["spec_id"],
        "effective_config": config, "model_config": model_config, "pre_model_settings": settings,
        "input_hashes": {str(path.relative_to(PROJECT)): digest(path) for path in inputs},
        "code_sha256": digest(Path(__file__)), "config_sha256": digest(COMMON_CONFIG), "model_config_sha256": digest(model_config_path),
        "validation": {"fe_absorption_self_test": True, "sample_key_unique": True, "target_fixed_effect": None, "strict_z_complete_case_only": True},
        "limitations": ["No target fixed effects by confirmed active-project specification.", "No causal interpretation.", "The project has no resolved uv lockfile; runtime identity is recorded above."],
    })
    (output / "diagnostics.json").write_text(json.dumps(diagnostics, ensure_ascii=False, indent=2) + "\n")
    write_findings(model_folder, model_name, coef, diagnostics)
    print(json.dumps({"model": model_name, "observations": diagnostics["observations"], "clusters": diagnostics["fixing_date_clusters"], "output": str(output.relative_to(PROJECT))}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
