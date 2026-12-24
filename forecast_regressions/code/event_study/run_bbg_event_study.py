#!/usr/bin/env python3
"""Event study of professional RMB forecast revisions around large PBOC fixing surprises.

Reuses the exact Section 8 Bloomberg Consensus CPR Surprise analysis sample
(162,110 rows, 873 fixing dates, 2018-06-04 to 2021-12-31) from
forecast_regressions/code/regress/run_s3_bloomberg_surprise.py without modifying
any existing data or memo files.

CLI stages:
  --stage estimate : run event-study estimation and write bbg_event_study.json
  --stage plot     : render bbg_event_study_path.png from bbg_event_study.json
  --stage all      : run estimate followed by plot (requires matplotlib)
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
import sys
from pathlib import Path

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
CODE_DIR = SCRIPT_DIR.parent
ROOT_DIR = CODE_DIR.parent
REGRESS_DIR = CODE_DIR / "regress"
for _dir in (SCRIPT_DIR, CODE_DIR, REGRESS_DIR):
    if str(_dir) not in sys.path:
        sys.path.insert(0, str(_dir))

DEFAULT_CONFIG_PATH = ROOT_DIR / "raw_data" / "config" / "bbg_event_study.json"
PANEL_KEY = ["date", "company", "target_id"]


class CheckFailed(Exception):
    def __init__(self, *, message: str) -> None:
        self.message = message
        super().__init__(message)


def stop_unless(*, check: bool, message: str) -> None:
    if not bool(check):
        raise CheckFailed(message=message)


def _resolve_path(*, base_directory: Path, raw_path: str) -> Path:
    candidate = Path(raw_path)
    if candidate.is_absolute():
        return candidate
    return (base_directory / candidate).resolve()


def _parse_iso_date(*, value: str, field_name: str) -> datetime.date:
    stop_unless(
        check=isinstance(value, str) and bool(value.strip()),
        message=f"{field_name} must be a non-empty ISO date string",
    )
    try:
        return datetime.date.fromisoformat(value.strip())
    except ValueError as exc:
        raise CheckFailed(message=f"{field_name} is not a valid ISO date: {value}") from exc


def validate_event_study_config(
    *,
    config_path: Path,
    base_directory: Path | None = None,
    require_inputs: bool = True,
) -> dict:
    resolved_cfg = Path(config_path).resolve()
    stop_unless(check=resolved_cfg.exists(), message=f"missing config file: {resolved_cfg}")
    loaded = json.loads(resolved_cfg.read_text(encoding="utf-8"))
    stop_unless(check=isinstance(loaded, dict), message="config must be a JSON object")

    for section in ("paths", "sample", "event_definition", "estimation", "plot"):
        stop_unless(check=section in loaded, message=f"config missing required section: {section}")

    root_dir = Path(base_directory).resolve() if base_directory is not None else ROOT_DIR
    paths_cfg = loaded["paths"]
    resolved_paths: dict[str, Path] = {}
    for key in (
        "bloomberg_workbook",
        "parent_panel",
        "regressors_panel",
        "s3_result_reference",
        "result_output",
        "figure_output",
    ):
        raw_val = paths_cfg.get(key)
        stop_unless(
            check=isinstance(raw_val, str) and bool(raw_val.strip()),
            message=f"paths.{key} must be a non-empty string",
        )
        resolved_paths[key] = _resolve_path(base_directory=root_dir, raw_path=raw_val)

    if require_inputs:
        for key in ("bloomberg_workbook", "parent_panel", "regressors_panel", "s3_result_reference"):
            stop_unless(
                check=resolved_paths[key].exists(),
                message=f"missing required input ({key}): {resolved_paths[key]}",
            )

    sheet_name = paths_cfg.get("bloomberg_sheet_name")
    stop_unless(
        check=isinstance(sheet_name, str) and bool(sheet_name.strip()),
        message="paths.bloomberg_sheet_name must be a non-empty string",
    )

    sample_cfg = loaded["sample"]
    start_date = _parse_iso_date(value=sample_cfg["start_date"], field_name="sample.start_date")
    end_date = _parse_iso_date(value=sample_cfg["end_date"], field_name="sample.end_date")
    stop_unless(check=start_date <= end_date, message="sample.start_date must be <= sample.end_date")
    expected_rows = sample_cfg["expected_analysis_rows"]
    expected_dates = sample_cfg["expected_analysis_dates"]
    stop_unless(
        check=isinstance(expected_rows, int) and expected_rows > 0,
        message="sample.expected_analysis_rows must be a positive integer",
    )
    stop_unless(
        check=isinstance(expected_dates, int) and expected_dates > 0,
        message="sample.expected_analysis_dates must be a positive integer",
    )

    ev_cfg = loaded["event_definition"]
    bandwidth = ev_cfg["lrv_bartlett_bandwidth"]
    kappa = ev_cfg["kappa_threshold"]
    win_pre = ev_cfg["window_pre_days"]
    win_post = ev_cfg["window_post_days"]
    ref_k = ev_cfg["reference_event_time"]
    min_gap = ev_cfg["non_overlapping_min_gap_days"]
    stop_unless(check=isinstance(bandwidth, int) and bandwidth >= 0, message="lrv_bartlett_bandwidth must be int >= 0")
    stop_unless(check=isinstance(kappa, (int, float)) and float(kappa) > 0.0, message="kappa_threshold must be > 0")
    stop_unless(check=isinstance(win_pre, int) and win_pre >= 2, message="window_pre_days must be int >= 2")
    stop_unless(check=isinstance(win_post, int) and win_post >= 1, message="window_post_days must be int >= 1")
    stop_unless(
        check=isinstance(ref_k, int) and -win_pre <= ref_k <= -1,
        message="reference_event_time must lie inside [-window_pre_days, -1]",
    )
    stop_unless(check=isinstance(min_gap, int) and min_gap >= 1, message="non_overlapping_min_gap_days must be int >= 1")

    est_cfg = loaded["estimation"]
    outcomes = est_cfg["outcomes"]
    fixed_effects = est_cfg["fixed_effects"]
    cluster_col = est_cfg["cluster_column"]
    absorb_tol = est_cfg["absorb_tolerance"]
    absorb_max_iter = est_cfg["absorb_max_iter"]
    stop_unless(check=isinstance(outcomes, list) and len(outcomes) > 0, message="estimation.outcomes must be non-empty")
    stop_unless(
        check=isinstance(fixed_effects, list) and len(fixed_effects) > 0,
        message="estimation.fixed_effects must be non-empty",
    )
    stop_unless(
        check=isinstance(cluster_col, str) and bool(cluster_col.strip()),
        message="estimation.cluster_column must be a non-empty string",
    )
    stop_unless(
        check=isinstance(absorb_tol, (int, float)) and float(absorb_tol) > 0.0,
        message="estimation.absorb_tolerance must be > 0",
    )
    stop_unless(
        check=isinstance(absorb_max_iter, int) and absorb_max_iter >= 1,
        message="estimation.absorb_max_iter must be int >= 1",
    )

    plot_cfg = loaded["plot"]
    figsize = plot_cfg.get("figsize")
    dpi = plot_cfg.get("dpi")
    stop_unless(
        check=isinstance(figsize, list) and len(figsize) == 2 and all(isinstance(v, (int, float)) and v > 0 for v in figsize),
        message="plot.figsize must be a 2-element list of positive numbers",
    )
    stop_unless(check=isinstance(dpi, int) and dpi >= 72, message="plot.dpi must be int >= 72")

    return {
        "spec_id": str(loaded.get("spec_id", "bbg_event_study")),
        "config_path": str(resolved_cfg),
        "paths": resolved_paths,
        "bloomberg_sheet_name": sheet_name.strip(),
        "start_date": start_date,
        "end_date": end_date,
        "expected_analysis_rows": expected_rows,
        "expected_analysis_dates": expected_dates,
        "lrv_bartlett_bandwidth": bandwidth,
        "kappa_threshold": float(kappa),
        "window_pre_days": win_pre,
        "window_post_days": win_post,
        "reference_event_time": ref_k,
        "non_overlapping_min_gap_days": min_gap,
        "outcomes": list(outcomes),
        "fixed_effects": list(fixed_effects),
        "cluster_column": cluster_col.strip(),
        "absorb_tolerance": float(absorb_tol),
        "absorb_max_iter": absorb_max_iter,
        "plot": plot_cfg,
    }


def select_non_overlapping_onsets(*, event_indices: list[int], min_gap_days: int) -> list[int]:
    """Greedily keep chronological event indices separated by at least min_gap_days fixing days."""
    ordered = sorted(int(i) for i in event_indices)
    kept: list[int] = []
    for idx in ordered:
        if not kept or (idx - kept[-1]) >= min_gap_days:
            kept.append(idx)
    return kept


def identify_event_sets(
    *,
    daily_dates: list,
    daily_surprises_bp: np.ndarray,
    panel_df,
    kappa: float,
    lrv_bandwidth: int,
    window_pre_days: int,
    window_post_days: int,
    min_gap_days: int,
) -> dict:
    """Identify qualifying event days under LRV-scaled daily, daily-SD-scaled, and cumulative kappa rules."""
    from run_s3_bloomberg_surprise import compute_bartlett_lrv

    n_days = len(daily_dates)
    stop_unless(check=n_days == len(daily_surprises_bp) and n_days > lrv_bandwidth, message="invalid daily surprise grid")
    date_to_idx = {d: i for i, d in enumerate(daily_dates)}

    sd_daily = float(np.std(daily_surprises_bp, ddof=1))
    lrv = float(compute_bartlett_lrv(values=daily_surprises_bp, bandwidth=lrv_bandwidth))
    sigma_lr = float(math.sqrt(lrv))
    stop_unless(check=sd_daily > 0.0 and sigma_lr > 0.0, message="non-positive daily or LRV standard deviation")

    cutoff_lrv_bp = kappa * sigma_lr
    cutoff_daily_bp = kappa * sd_daily

    def _build_event_records(*, indices: list[int], scale_denom: float, rule_name: str) -> list[dict]:
        clean_set = set(select_non_overlapping_onsets(event_indices=indices, min_gap_days=min_gap_days))
        records: list[dict] = []
        for pos, idx in enumerate(sorted(indices)):
            prev_gap = (idx - sorted(indices)[pos - 1]) if pos > 0 else None
            next_gap = (sorted(indices)[pos + 1] - idx) if pos + 1 < len(indices) else None
            pre_avail = min(idx, window_pre_days)
            post_avail = min(n_days - 1 - idx, window_post_days)
            s_bp = float(daily_surprises_bp[idx])
            records.append(
                {
                    "date": daily_dates[idx].date().isoformat(),
                    "fixing_day_pos": int(idx),
                    "bbg_surprise_bp": s_bp,
                    "standardized_value": float(s_bp / scale_denom),
                    "sign": "negative" if s_bp < 0.0 else "positive",
                    "rule": rule_name,
                    "is_clean_onset": bool(idx in clean_set),
                    "overlaps_within_window": bool(
                        (prev_gap is not None and prev_gap <= window_post_days)
                        or (next_gap is not None and next_gap <= window_pre_days)
                    ),
                    "prev_event_gap_days": int(prev_gap) if prev_gap is not None else None,
                    "next_event_gap_days": int(next_gap) if next_gap is not None else None,
                    "pre_days_available": int(pre_avail),
                    "post_days_available": int(post_avail),
                    "full_window_available": bool(pre_avail == window_pre_days and post_avail == window_post_days),
                }
            )
        return records

    lrv_indices = [i for i, s in enumerate(daily_surprises_bp) if abs(float(s)) > cutoff_lrv_bp]
    daily_neg_indices = [i for i, s in enumerate(daily_surprises_bp) if float(s) < -cutoff_daily_bp]
    daily_pos_indices = [i for i, s in enumerate(daily_surprises_bp) if float(s) > cutoff_daily_bp]

    # Exact Section 8.3 cumulative spell-crossing dates: first day a (company, target_id) spell exceeds knot_z_258
    ordered = panel_df.sort_values(["company", "target_id", "date"]).reset_index(drop=True)
    prev_l = ordered.groupby(["company", "target_id"])["L"].shift(1)
    new_spell = prev_l.isna() | (ordered["L"] <= prev_l)
    spell_id = new_spell.groupby([ordered["company"], ordered["target_id"]]).cumsum()
    exceed_neg = (ordered["m"] > 0) & (ordered["Zminus"] > ordered["knot_z_258"])
    exceed_pos = (ordered["m"] > 0) & (ordered["Zplus"] > ordered["knot_z_258"])
    prev_ex_neg = exceed_neg.astype(int).groupby([ordered["company"], ordered["target_id"], spell_id]).shift(1)
    first_cross_neg = exceed_neg & (prev_ex_neg.fillna(0).astype(int) == 0)
    in_band_prior = prev_ex_neg.notna() & (prev_ex_neg.fillna(1).astype(int) == 0)
    clean_first_cross_neg = exceed_neg & in_band_prior

    cross_counts = ordered.loc[first_cross_neg].groupby("date").size().to_dict()
    clean_cross_counts = ordered.loc[clean_first_cross_neg].groupby("date").size().to_dict()
    cum_indices = sorted(date_to_idx[d] for d in cross_counts)
    cum_clean_set = set(select_non_overlapping_onsets(event_indices=cum_indices, min_gap_days=min_gap_days))

    cum_records: list[dict] = []
    for pos, idx in enumerate(cum_indices):
        d_ts = daily_dates[idx]
        prev_gap = (idx - cum_indices[pos - 1]) if pos > 0 else None
        next_gap = (cum_indices[pos + 1] - idx) if pos + 1 < len(cum_indices) else None
        cum_records.append(
            {
                "date": d_ts.date().isoformat(),
                "fixing_day_pos": int(idx),
                "bbg_surprise_bp": float(daily_surprises_bp[idx]),
                "prev_day_surprise_bp": float(daily_surprises_bp[idx - 1]) if idx > 0 else None,
                "spells_crossing_total": int(cross_counts[d_ts]),
                "spells_crossing_from_in_band": int(clean_cross_counts.get(d_ts, 0)),
                "is_clean_onset": bool(idx in cum_clean_set),
                "prev_event_gap_days": int(prev_gap) if prev_gap is not None else None,
                "next_event_gap_days": int(next_gap) if next_gap is not None else None,
                "pre_days_available": int(min(idx, window_pre_days)),
                "post_days_available": int(min(n_days - 1 - idx, window_post_days)),
                "full_window_available": bool(
                    min(idx, window_pre_days) == window_pre_days
                    and min(n_days - 1 - idx, window_post_days) == window_post_days
                ),
            }
        )

    return {
        "scaling": {
            "n_daily_obs": int(n_days),
            "mean_daily_bp": float(np.mean(daily_surprises_bp)),
            "sd_daily_bp": sd_daily,
            "bartlett_lrv_bp2": lrv,
            "sigma_lr_bp": sigma_lr,
            "kappa_threshold": float(kappa),
            "cutoff_lrv_bp": cutoff_lrv_bp,
            "cutoff_daily_sd_bp": cutoff_daily_bp,
        },
        "daily_lrv_258": _build_event_records(
            indices=lrv_indices,
            scale_denom=sigma_lr,
            rule_name="daily_lrv_258",
        ),
        "daily_sd_258_neg": _build_event_records(
            indices=daily_neg_indices,
            scale_denom=sd_daily,
            rule_name="daily_sd_258_neg",
        ),
        "daily_sd_258_pos": _build_event_records(
            indices=daily_pos_indices,
            scale_denom=sd_daily,
            rule_name="daily_sd_258_pos",
        ),
        "cum_spell_258_neg_dates": cum_records,
        "cum_spell_258_summary": {
            "total_exceed_neg_rows": int(exceed_neg.sum()),
            "total_exceed_pos_rows": int(exceed_pos.sum()),
            "total_spell_first_crossings_neg": int(first_cross_neg.sum()),
            "in_band_spell_first_crossings_neg": int(clean_first_cross_neg.sum()),
            "unique_crossing_dates_neg": int(len(cum_indices)),
            "clean_onset_crossing_dates_neg": int(len(cum_clean_set)),
        },
    }


def build_stacked_event_panel(
    *,
    panel_df,
    daily_dates: list,
    event_positions: list[int],
    window_pre_days: int,
    window_post_days: int,
):
    """Stack institution-target-date rows in [-window_pre_days, +window_post_days] around each event."""
    import pandas as pd

    date_to_pos = {d: i for i, d in enumerate(daily_dates)}
    pos_series = panel_df["date"].map(date_to_pos)
    stop_unless(check=not bool(pos_series.isna().any()), message="panel contains dates outside fixing calendar")
    base = panel_df.copy()
    base["fixing_day_pos"] = pos_series.astype(int)

    frames = []
    for event_id, ev_pos in enumerate(sorted(event_positions)):
        lo = ev_pos - window_pre_days
        hi = ev_pos + window_post_days
        sub = base[(base["fixing_day_pos"] >= lo) & (base["fixing_day_pos"] <= hi)].copy()
        sub["event_id"] = int(event_id)
        sub["event_date"] = daily_dates[ev_pos].date().isoformat()
        sub["event_time"] = (sub["fixing_day_pos"] - ev_pos).astype(int)
        frames.append(sub)

    stop_unless(check=len(frames) > 0, message="no event windows could be stacked")
    return pd.concat(frames, ignore_index=True)


def _summarize_window_slice(*, frame) -> dict:
    n = int(len(frame))
    stop_unless(check=n > 0, message="cannot summarize empty event-study window slice")
    rev = frame[frame["D"].astype(int) == 1]
    n_rev = int(len(rev))
    n_du = int(frame["Du"].sum())
    n_dd = int(frame["Dd"].sum())
    y_all = frame["Y"].to_numpy(dtype=float)

    if n_rev > 0:
        y_rev = rev["Y"].to_numpy(dtype=float)
        cond_stats = {
            "n_revisions": n_rev,
            "share_up_given_revision": float(n_du / n_rev),
            "mean_bp": float(np.mean(y_rev)),
            "sd_bp": float(np.std(y_rev, ddof=1)) if n_rev > 1 else None,
            "p10_bp": float(np.quantile(y_rev, 0.10)),
            "p25_bp": float(np.quantile(y_rev, 0.25)),
            "median_bp": float(np.quantile(y_rev, 0.50)),
            "p75_bp": float(np.quantile(y_rev, 0.75)),
            "p90_bp": float(np.quantile(y_rev, 0.90)),
        }
    else:
        cond_stats = {
            "n_revisions": 0,
            "share_up_given_revision": None,
            "mean_bp": None,
            "sd_bp": None,
            "p10_bp": None,
            "p25_bp": None,
            "median_bp": None,
            "p75_bp": None,
            "p90_bp": None,
        }

    return {
        "n_obs": n,
        "n_unique_dates": int(frame["date"].nunique()),
        "n_revisions": n_rev,
        "n_up": n_du,
        "n_down": n_dd,
        "rate_D_pct": float(100.0 * n_rev / n),
        "rate_Du_pct": float(100.0 * n_du / n),
        "rate_Dd_pct": float(100.0 * n_dd / n),
        "mean_Dminus_pct": float(100.0 * np.mean(frame["Dminus"].to_numpy(dtype=float))),
        "mean_Y_uncond_bp": float(np.mean(y_all)),
        "conditional_Y": cond_stats,
    }


def _before_after_tests(*, pre_df, post_df, cluster_column: str) -> dict:
    import pandas as pd
    from scipy import stats
    from bridge import ols_cluster

    combined = pd.concat(
        [pre_df.assign(_is_post=0.0), post_df.assign(_is_post=1.0)],
        ignore_index=True,
    )
    design = np.column_stack([np.ones(len(combined), dtype=float), combined["_is_post"].to_numpy(dtype=float)])
    out: dict[str, dict] = {}
    for col in ("D", "Du", "Dd", "Dminus", "Y"):
        est = ols_cluster(
            combined[col].to_numpy(dtype=float),
            design,
            combined,
            [],
            [cluster_column],
            None,
        )
        out[col] = {
            "diff_post_minus_pre": float(est["beta"][1]),
            "se_clustered": float(est["se"][1]),
            "t_clustered": float(est["t"][1]),
            "p_clustered": float(est["p"][1]),
            "clusters": int(est["clusters"]),
        }

    pre_rev = pre_df.loc[pre_df["D"].astype(int) == 1, "Y"].to_numpy(dtype=float)
    post_rev = post_df.loc[post_df["D"].astype(int) == 1, "Y"].to_numpy(dtype=float)
    if len(pre_rev) >= 2 and len(post_rev) >= 2:
        welch = stats.ttest_ind(post_rev, pre_rev, equal_var=False)
        mwu = stats.mannwhitneyu(post_rev, pre_rev, alternative="two-sided")
        rev_comb = pd.concat(
            [
                pre_df[pre_df["D"].astype(int) == 1].assign(_is_post=0.0),
                post_df[post_df["D"].astype(int) == 1].assign(_is_post=1.0),
            ],
            ignore_index=True,
        )
        rev_x = np.column_stack([np.ones(len(rev_comb), dtype=float), rev_comb["_is_post"].to_numpy(dtype=float)])
        rev_est = ols_cluster(
            rev_comb["Y"].to_numpy(dtype=float),
            rev_x,
            rev_comb,
            [],
            [cluster_column],
            None,
        )
        out["conditional_Y"] = {
            "diff_post_minus_pre_bp": float(np.mean(post_rev) - np.mean(pre_rev)),
            "se_clustered_bp": float(rev_est["se"][1]),
            "t_clustered": float(rev_est["t"][1]),
            "p_clustered": float(rev_est["p"][1]),
            "welch_t": float(welch.statistic),
            "welch_p": float(welch.pvalue),
            "mann_whitney_u": float(mwu.statistic),
            "mann_whitney_p": float(mwu.pvalue),
        }
    else:
        out["conditional_Y"] = None
    return out


def estimate_event_study_for_set(
    *,
    stacked_df,
    n_events: int,
    window_pre_days: int,
    window_post_days: int,
    reference_event_time: int,
    outcomes: list[str],
    fixed_effects: list[str],
    cluster_column: str,
    absorb_tolerance: float,
    absorb_max_iter: int,
) -> dict:
    """Compute distribution comparison, event-time FE regressions, cumulative paths, and parallel-trends checks."""
    from scipy import stats
    from bridge import absorb, ols_cluster

    k_grid = list(range(-window_pre_days, window_post_days + 1))
    active_ks = [k for k in k_grid if k != reference_event_time]

    pre_df = stacked_df[(stacked_df["event_time"] >= -window_pre_days) & (stacked_df["event_time"] <= -1)]
    day0_df = stacked_df[stacked_df["event_time"] == 0]
    post_df = stacked_df[(stacked_df["event_time"] >= 1) & (stacked_df["event_time"] <= window_post_days)]
    post_incl0_df = stacked_df[(stacked_df["event_time"] >= 0) & (stacked_df["event_time"] <= window_post_days)]

    distribution = {
        "pre_m10_to_m1": _summarize_window_slice(frame=pre_df),
        "event_day_0": _summarize_window_slice(frame=day0_df),
        "post_p1_to_p10": _summarize_window_slice(frame=post_df),
        "post_0_to_p10": _summarize_window_slice(frame=post_incl0_df),
        "tests_post_p1_p10_vs_pre": _before_after_tests(
            pre_df=pre_df,
            post_df=post_df,
            cluster_column=cluster_column,
        ),
        "tests_post_0_p10_vs_pre": _before_after_tests(
            pre_df=pre_df,
            post_df=post_incl0_df,
            cluster_column=cluster_column,
        ),
    }

    # Raw pooled means by event time k
    raw_by_k: list[dict] = []
    pre_means = {col: float(pre_df[col].mean()) for col in ("D", "Du", "Dd", "Dminus", "Y")}
    raw_cum = {col: 0.0 for col in ("D", "Du", "Dd", "Dminus", "Y")}
    raw_rows_tmp: dict[int, dict] = {}
    for k in k_grid:
        sub_k = stacked_df[stacked_df["event_time"] == k]
        stop_unless(check=len(sub_k) > 0, message=f"event_time k={k} has zero stacked rows")
        raw_rows_tmp[k] = {
            "k": int(k),
            "n_obs": int(len(sub_k)),
            "n_dates": int(sub_k[cluster_column].nunique()),
            "D": float(sub_k["D"].mean()),
            "Du": float(sub_k["Du"].mean()),
            "Dd": float(sub_k["Dd"].mean()),
            "Dminus": float(sub_k["Dminus"].mean()),
            "Y": float(sub_k["Y"].mean()),
        }
    # Normalize raw excess cumulative path to 0 at k = reference_event_time
    for col in ("D", "Du", "Dd", "Dminus", "Y"):
        excess = {k: raw_rows_tmp[k][col] - pre_means[col] for k in k_grid}
        raw_rows_tmp[reference_event_time][f"cum_excess_{col}"] = 0.0
        acc = 0.0
        for k in range(reference_event_time + 1, window_post_days + 1):
            acc += excess[k]
            raw_rows_tmp[k][f"cum_excess_{col}"] = float(acc)
        acc = 0.0
        for k in range(reference_event_time - 1, -window_pre_days - 1, -1):
            acc -= excess[k + 1]
            raw_rows_tmp[k][f"cum_excess_{col}"] = float(acc)
    for k in k_grid:
        raw_by_k.append(raw_rows_tmp[k])

    # Event-time FE regressions + parallel trends require >= 2 distinct events / clusters > params
    unique_dates = int(stacked_df[cluster_column].nunique())
    run_fe = n_events >= 2 and unique_dates > len(active_ks) + 2

    fe_results: dict[str, dict] = {}
    if run_fe:
        work = stacked_df.copy()
        dummy_cols: list[str] = []
        for k in active_ks:
            cname = f"ek_{k:+d}".replace("+", "p").replace("-", "m")
            work[cname] = (work["event_time"] == k).astype(float)
            dummy_cols.append(cname)

        pre_work = pre_df.copy()
        pre_work["pre_linear_k"] = pre_work["event_time"].astype(float)

        for outcome in outcomes:
            absorbed, levels = absorb(
                work,
                dummy_cols + [outcome],
                list(fixed_effects),
                tol=absorb_tolerance,
                max_iter=absorb_max_iter,
            )
            design = np.column_stack([np.ones(len(work), dtype=float), absorbed[:, :-1]])
            est = ols_cluster(
                absorbed[:, -1],
                design,
                work,
                list(fixed_effects),
                [cluster_column],
                levels,
            )
            beta = est["beta"]
            cov = est["cov"]
            se = est["se"]
            tvals = est["t"]
            pvals = est["p"]
            clusters = int(est["clusters"])

            # Map event time k -> parameter index in beta (0 is intercept)
            k_to_idx = {k: i + 1 for i, k in enumerate(active_ks)}

            event_time_coefs: list[dict] = []
            for k in k_grid:
                if k == reference_event_time:
                    event_time_coefs.append(
                        {"k": int(k), "beta": 0.0, "se": 0.0, "t": None, "p": None, "is_reference": True}
                    )
                else:
                    j = k_to_idx[k]
                    event_time_coefs.append(
                        {
                            "k": int(k),
                            "beta": float(beta[j]),
                            "se": float(se[j]),
                            "t": float(tvals[j]),
                            "p": float(pvals[j]),
                            "is_reference": False,
                        }
                    )

            # Analytical cumulative path normalized to 0 at k = reference_event_time
            cum_path: list[dict] = []
            t_crit = float(stats.t.ppf(0.975, max(clusters - 1, 1)))
            for k in k_grid:
                w = np.zeros(len(beta), dtype=float)
                if k > reference_event_time:
                    for j_k in range(reference_event_time + 1, k + 1):
                        if j_k in k_to_idx:
                            w[k_to_idx[j_k]] = 1.0
                elif k < reference_event_time:
                    for j_k in range(k + 1, reference_event_time + 1):
                        if j_k in k_to_idx:
                            w[k_to_idx[j_k]] = -1.0
                c_val = float(w @ beta)
                c_var = float(w @ cov @ w)
                c_se = float(math.sqrt(max(c_var, 0.0)))
                cum_path.append(
                    {
                        "k": int(k),
                        "cum_beta": c_val,
                        "cum_se": c_se,
                        "ci95_low": float(c_val - t_crit * c_se),
                        "ci95_high": float(c_val + t_crit * c_se),
                    }
                )

            # Parallel-trends check 1: Joint Wald test H0: theta_{-10} = ... = theta_{-2} = 0
            pre_ks = [k for k in active_ks if k < 0]
            pre_idxs = [k_to_idx[k] for k in pre_ks]
            b_pre = beta[pre_idxs]
            v_pre = cov[np.ix_(pre_idxs, pre_idxs)]
            v_pre_inv = np.linalg.pinv(v_pre)
            joint_chi2 = float(b_pre @ v_pre_inv @ b_pre)
            df_pre = len(pre_ks)
            joint_p_chi2 = float(stats.chi2.sf(joint_chi2, df_pre))
            joint_f = joint_chi2 / df_pre
            joint_p_f = float(stats.f.sf(joint_f, df_pre, max(clusters - 1, 1)))

            # Parallel-trends check 2: Linear pre-trend slope on k in [-10, -1] with identical FE & CR1 SEs
            pre_abs, pre_lvls = absorb(
                pre_work,
                ["pre_linear_k", outcome],
                list(fixed_effects),
                tol=absorb_tolerance,
                max_iter=absorb_max_iter,
            )
            pre_x = np.column_stack([np.ones(len(pre_work), dtype=float), pre_abs[:, 0]])
            pre_est = ols_cluster(
                pre_abs[:, 1],
                pre_x,
                pre_work,
                list(fixed_effects),
                [cluster_column],
                pre_lvls,
            )

            # Average post [1..10] vs average pre [-10..-1] contrast (with theta_{-1} = 0)
            w_diff = np.zeros(len(beta), dtype=float)
            for k in range(1, window_post_days + 1):
                w_diff[k_to_idx[k]] = 1.0 / window_post_days
            for k in pre_ks:
                w_diff[k_to_idx[k]] = -1.0 / window_pre_days
            diff_val = float(w_diff @ beta)
            diff_se = float(math.sqrt(max(float(w_diff @ cov @ w_diff), 0.0)))
            diff_t = float(diff_val / diff_se) if diff_se > 0.0 else None
            diff_p = float(2.0 * stats.t.sf(abs(diff_t), max(clusters - 1, 1))) if diff_t is not None else None

            # Cumulative post [0..10] sum and [1..10] sum
            w_post0 = np.zeros(len(beta), dtype=float)
            w_post1 = np.zeros(len(beta), dtype=float)
            for k in range(0, window_post_days + 1):
                w_post0[k_to_idx[k]] = 1.0
            for k in range(1, window_post_days + 1):
                w_post1[k_to_idx[k]] = 1.0
            p0_val = float(w_post0 @ beta)
            p0_se = float(math.sqrt(max(float(w_post0 @ cov @ w_post0), 0.0)))
            p0_t = float(p0_val / p0_se) if p0_se > 0.0 else None
            p0_p = float(2.0 * stats.t.sf(abs(p0_t), max(clusters - 1, 1))) if p0_t is not None else None

            p1_val = float(w_post1 @ beta)
            p1_se = float(math.sqrt(max(float(w_post1 @ cov @ w_post1), 0.0)))
            p1_t = float(p1_val / p1_se) if p1_se > 0.0 else None
            p1_p = float(2.0 * stats.t.sf(abs(p1_t), max(clusters - 1, 1))) if p1_t is not None else None

            fe_results[outcome] = {
                "n_obs": int(est["n"]),
                "clusters": clusters,
                "fe_levels": {col: int(lvl) for col, lvl in zip(fixed_effects, levels)},
                "event_time_coefs": event_time_coefs,
                "cumulative_path": cum_path,
                "parallel_trends": {
                    "joint_pre_chi2": joint_chi2,
                    "joint_pre_df": int(df_pre),
                    "joint_pre_p_chi2": joint_p_chi2,
                    "joint_pre_f": joint_f,
                    "joint_pre_p_f": joint_p_f,
                    "linear_pre_slope": float(pre_est["beta"][1]),
                    "linear_pre_se": float(pre_est["se"][1]),
                    "linear_pre_t": float(pre_est["t"][1]),
                    "linear_pre_p": float(pre_est["p"][1]),
                    "linear_pre_clusters": int(pre_est["clusters"]),
                },
                "post_summary": {
                    "avg_post_1_10_minus_avg_pre": diff_val,
                    "avg_diff_se": diff_se,
                    "avg_diff_t": diff_t,
                    "avg_diff_p": diff_p,
                    "cum_0_to_10": p0_val,
                    "cum_0_to_10_se": p0_se,
                    "cum_0_to_10_t": p0_t,
                    "cum_0_to_10_p": p0_p,
                    "cum_1_to_10": p1_val,
                    "cum_1_to_10_se": p1_se,
                    "cum_1_to_10_t": p1_t,
                    "cum_1_to_10_p": p1_p,
                },
            }

    return {
        "n_events": int(n_events),
        "n_stacked_obs": int(len(stacked_df)),
        "n_unique_calendar_dates": unique_dates,
        "fe_regression_computed": bool(run_fe),
        "distribution": distribution,
        "raw_by_event_time": raw_by_k,
        "fe_event_study": fe_results,
    }


def run_event_study_estimation(
    *,
    config_path: Path = DEFAULT_CONFIG_PATH,
    base_directory: Path | None = None,
) -> dict:
    """Execute full Bloomberg Surprise event-study estimation and write JSON artifact."""
    import pandas as pd
    from run_s3_bloomberg_surprise import load_bloomberg_consensus_xlsx

    cfg = validate_event_study_config(
        config_path=config_path,
        base_directory=base_directory,
        require_inputs=True,
    )
    paths = cfg["paths"]

    bbg = load_bloomberg_consensus_xlsx(
        path=paths["bloomberg_workbook"],
        sheet_name=cfg["bloomberg_sheet_name"],
    )
    daily_df = bbg["daily_df"].copy()
    start_ts = pd.Timestamp(cfg["start_date"])
    end_ts = pd.Timestamp(cfg["end_date"])
    daily_win = daily_df[(daily_df["fixing_date"] >= start_ts) & (daily_df["fixing_date"] <= end_ts)].sort_values(
        "fixing_date"
    ).reset_index(drop=True)
    stop_unless(
        check=len(daily_win) == cfg["expected_analysis_dates"],
        message=f"expected {cfg['expected_analysis_dates']} Bloomberg dates, found {len(daily_win)}",
    )

    parent_df = pd.read_csv(paths["parent_panel"], parse_dates=["date"])
    reg_cols = ["date", "company", "target_id", "analysis_sample", "m", "Zplus", "Zminus", "knot_z_258"]
    reg_df = pd.read_csv(paths["regressors_panel"], usecols=reg_cols, parse_dates=["date"])
    merged = parent_df.merge(reg_df, on=PANEL_KEY, how="inner", validate="one_to_one")
    stop_unless(check=len(merged) == len(parent_df), message="parent and regressor panels failed 1-to-1 merge")
    analysis_df = merged[merged["analysis_sample"].astype(bool)].copy()
    stop_unless(
        check=len(analysis_df) == cfg["expected_analysis_rows"],
        message=f"expected {cfg['expected_analysis_rows']} analysis rows, found {len(analysis_df)}",
    )
    stop_unless(
        check=int(analysis_df["date"].nunique()) == cfg["expected_analysis_dates"],
        message=f"expected {cfg['expected_analysis_dates']} unique analysis dates, found {analysis_df['date'].nunique()}",
    )
    analysis_df["Dminus"] = analysis_df["Du"].astype(float) - analysis_df["Dd"].astype(float)

    daily_dates = list(daily_win["fixing_date"])
    daily_surprises_bp = daily_win["bbg_surprise_bp"].to_numpy(dtype=float)

    # Verify exact calendar alignment between Bloomberg daily grid and analysis panel
    stop_unless(
        check=set(daily_dates) == set(analysis_df["date"].unique()),
        message="analysis panel dates do not match Bloomberg fixing calendar",
    )

    events = identify_event_sets(
        daily_dates=daily_dates,
        daily_surprises_bp=daily_surprises_bp,
        panel_df=analysis_df,
        kappa=cfg["kappa_threshold"],
        lrv_bandwidth=cfg["lrv_bartlett_bandwidth"],
        window_pre_days=cfg["window_pre_days"],
        window_post_days=cfg["window_post_days"],
        min_gap_days=cfg["non_overlapping_min_gap_days"],
    )

    # Verify scaling matches Section 8 S3 reference JSON
    s3_ref = json.loads(paths["s3_result_reference"].read_text(encoding="utf-8"))
    ref_sigma = s3_ref["audits"]["regressors"]["sigma"]
    ref_sigma_lr = float(ref_sigma["sigma_lr_bp"])
    ref_sd_daily = float(ref_sigma["sd_bp"])
    stop_unless(
        check=abs(events["scaling"]["sigma_lr_bp"] - ref_sigma_lr) < 1e-8,
        message=f"sigma_lr mismatch vs Section 8 reference: {events['scaling']['sigma_lr_bp']} vs {ref_sigma_lr}",
    )
    stop_unless(
        check=abs(events["scaling"]["sd_daily_bp"] - ref_sd_daily) < 1e-8,
        message=f"sd_daily mismatch vs Section 8 reference: {events['scaling']['sd_daily_bp']} vs {ref_sd_daily}",
    )

    study_specs: dict[str, list[int]] = {
        "daily_lrv_258_all": [r["fixing_day_pos"] for r in events["daily_lrv_258"]],
        "daily_sd_258_neg_all": [r["fixing_day_pos"] for r in events["daily_sd_258_neg"]],
        "daily_sd_258_neg_clean": [r["fixing_day_pos"] for r in events["daily_sd_258_neg"] if r["is_clean_onset"]],
        "daily_sd_258_pos_all": [r["fixing_day_pos"] for r in events["daily_sd_258_pos"]],
        "cum_spell_258_neg_all_dates": [r["fixing_day_pos"] for r in events["cum_spell_258_neg_dates"]],
        "cum_spell_258_neg_clean_dates": [
            r["fixing_day_pos"] for r in events["cum_spell_258_neg_dates"] if r["is_clean_onset"]
        ],
    }

    studies: dict[str, dict] = {}
    for study_name, positions in study_specs.items():
        if not positions:
            studies[study_name] = {"n_events": 0, "skipped_reason": "zero qualifying events"}
            continue
        stacked = build_stacked_event_panel(
            panel_df=analysis_df,
            daily_dates=daily_dates,
            event_positions=positions,
            window_pre_days=cfg["window_pre_days"],
            window_post_days=cfg["window_post_days"],
        )
        studies[study_name] = estimate_event_study_for_set(
            stacked_df=stacked,
            n_events=len(positions),
            window_pre_days=cfg["window_pre_days"],
            window_post_days=cfg["window_post_days"],
            reference_event_time=cfg["reference_event_time"],
            outcomes=cfg["outcomes"],
            fixed_effects=cfg["fixed_effects"],
            cluster_column=cfg["cluster_column"],
            absorb_tolerance=cfg["absorb_tolerance"],
            absorb_max_iter=cfg["absorb_max_iter"],
        )

    payload = {
        "spec_id": cfg["spec_id"],
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "config": {
            "start_date": cfg["start_date"].isoformat(),
            "end_date": cfg["end_date"].isoformat(),
            "kappa_threshold": cfg["kappa_threshold"],
            "lrv_bartlett_bandwidth": cfg["lrv_bartlett_bandwidth"],
            "window_pre_days": cfg["window_pre_days"],
            "window_post_days": cfg["window_post_days"],
            "reference_event_time": cfg["reference_event_time"],
            "non_overlapping_min_gap_days": cfg["non_overlapping_min_gap_days"],
            "outcomes": cfg["outcomes"],
            "fixed_effects": cfg["fixed_effects"],
            "cluster_column": cfg["cluster_column"],
        },
        "sample_audit": {
            "n_analysis_rows": int(len(analysis_df)),
            "n_analysis_dates": int(analysis_df["date"].nunique()),
            "date_min": analysis_df["date"].min().date().isoformat(),
            "date_max": analysis_df["date"].max().date().isoformat(),
            "n_revisions": int(analysis_df["D"].sum()),
            "n_up": int(analysis_df["Du"].sum()),
            "n_down": int(analysis_df["Dd"].sum()),
            "workbook_sha256": bbg["workbook_sha256"],
        },
        "events": events,
        "studies": studies,
    }

    out_path = paths["result_output"]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def render_event_study_figure(
    *,
    config_path: Path = DEFAULT_CONFIG_PATH,
    base_directory: Path | None = None,
) -> Path:
    """Render minimal publication-style cumulative revision path figure from bbg_event_study.json."""
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise CheckFailed(
            message="matplotlib is required for --stage plot (run with an environment that provides matplotlib)"
        ) from exc

    cfg = validate_event_study_config(
        config_path=config_path,
        base_directory=base_directory,
        require_inputs=False,
    )
    result_path = cfg["paths"]["result_output"]
    figure_path = cfg["paths"]["figure_output"]
    stop_unless(check=result_path.exists(), message=f"missing event study JSON for plotting: {result_path}")
    data = json.loads(result_path.read_text(encoding="utf-8"))

    plot_cfg = cfg["plot"]
    colors = plot_cfg["colors"]
    show_grid = bool(plot_cfg.get("show_grid", False))

    panels = [
        (
            "daily_sd_258_neg_all",
            r"All negative daily events ($s_t < -2.58\,s_{\mathrm{daily}}$, $N_e = "
            + str(data["studies"]["daily_sd_258_neg_all"]["n_events"])
            + r"$)",
        ),
        (
            "daily_sd_258_neg_clean",
            r"Clean non-overlapping negative onsets (gap $\geq 11$d, $N_e = "
            + str(data["studies"]["daily_sd_258_neg_clean"]["n_events"])
            + r"$)",
        ),
    ]

    fig, axes = plt.subplots(
        nrows=2,
        ncols=2,
        figsize=tuple(plot_cfg["figsize"]),
        dpi=int(plot_cfg["dpi"]),
        sharex=True,
    )

    for row_idx, (study_key, row_title) in enumerate(panels):
        study = data["studies"][study_key]
        fe = study["fe_event_study"]
        stop_unless(check=bool(study["fe_regression_computed"]), message=f"FE event study missing for {study_key}")

        # Left column: Cumulative Du, Dd, Dminus (in percentage points)
        ax_prob = axes[row_idx, 0]
        ks = np.array([pt["k"] for pt in fe["Dminus"]["cumulative_path"]], dtype=int)
        for out_key, label, ls in (
            ("Du", r"$Du$ (up / weaker RMB)", "-"),
            ("Dd", r"$Dd$ (down / stronger RMB)", "--"),
            ("Dminus", r"$D^- = Du - Dd$ (net)", "-"),
        ):
            pts = fe[out_key]["cumulative_path"]
            vals = np.array([pt["cum_beta"] * 100.0 for pt in pts], dtype=float)
            lw = 2.0 if out_key == "Dminus" else 1.5
            ax_prob.plot(ks, vals, color=colors[out_key], linestyle=ls, linewidth=lw, marker="o", markersize=3.0, label=label)
            if out_key == "Dminus":
                lo = np.array([pt["ci95_low"] * 100.0 for pt in pts], dtype=float)
                hi = np.array([pt["ci95_high"] * 100.0 for pt in pts], dtype=float)
                ax_prob.fill_between(ks, lo, hi, color=colors[out_key], alpha=0.12, linewidth=0)

        ax_prob.axhline(0.0, color="#666666", linewidth=0.8, linestyle=":")
        ax_prob.axvline(-0.5, color="#444444", linewidth=1.0, linestyle="--")
        pt_du = fe["Du"]["parallel_trends"]
        pt_dm = fe["Dminus"]["parallel_trends"]
        ax_prob.set_title(row_title, fontsize=10, pad=6)
        ax_prob.set_ylabel(r"Cumulative prob. change (pp, $k=-1$ ref.)", fontsize=9)
        ax_prob.text(
            0.02,
            0.96,
            rf"Pre-trend $p$: $Du$={pt_du['joint_pre_p_chi2']:.3f}, $D^-$={pt_dm['joint_pre_p_chi2']:.3f}",
            transform=ax_prob.transAxes,
            va="top",
            ha="left",
            fontsize=8.2,
            color="#333333",
        )
        if row_idx == 0:
            ax_prob.legend(frameon=False, fontsize=8, loc="lower left")

        # Right column: Cumulative unconditional mean revision Y (bps)
        ax_y = axes[row_idx, 1]
        y_pts = fe["Y"]["cumulative_path"]
        y_vals = np.array([pt["cum_beta"] for pt in y_pts], dtype=float)
        y_lo = np.array([pt["ci95_low"] for pt in y_pts], dtype=float)
        y_hi = np.array([pt["ci95_high"] for pt in y_pts], dtype=float)
        ax_y.plot(ks, y_vals, color=colors["Y"], linewidth=2.0, marker="o", markersize=3.2, label=r"Cumulative $\hat{\theta}_k$ ($Y^{\mathrm{rev}}$, bp)")
        ax_y.fill_between(ks, y_lo, y_hi, color=colors["Y"], alpha=0.14, linewidth=0)
        ax_y.axhline(0.0, color="#666666", linewidth=0.8, linestyle=":")
        ax_y.axvline(-0.5, color="#444444", linewidth=1.0, linestyle="--")
        pt_y = fe["Y"]["parallel_trends"]
        ax_y.set_title(r"Cumulative revision magnitude $Y^{\mathrm{rev}}$ (bp)", fontsize=10, pad=6)
        ax_y.set_ylabel(r"Cumulative $\Delta Y^{\mathrm{rev}}$ (bp, $k=-1$ ref.)", fontsize=9)
        ax_y.text(
            0.02,
            0.96,
            rf"Pre-trend joint $p$={pt_y['joint_pre_p_chi2']:.3f}; slope $p$={pt_y['linear_pre_p']:.3f}",
            transform=ax_y.transAxes,
            va="top",
            ha="left",
            fontsize=8.2,
            color="#333333",
        )

        for ax in (ax_prob, ax_y):
            ax.grid(show_grid)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.set_xticks(range(-10, 11, 2))
            if row_idx == 1:
                ax.set_xlabel(r"Event time $k$ (fixing days relative to large PBOC surprise)", fontsize=9)

    fig.tight_layout()
    figure_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(figure_path, dpi=int(plot_cfg["dpi"]))
    plt.close(fig)
    return figure_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Bloomberg Consensus CPR Surprise Event Study")
    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG_PATH,
        help="Path to bbg_event_study.json",
    )
    parser.add_argument(
        "--stage",
        choices=("estimate", "plot", "all"),
        default="all",
        help="Execution stage: estimate, plot, or all",
    )
    args = parser.parse_args()

    if args.stage in ("estimate", "all"):
        run_event_study_estimation(config_path=args.config)
    if args.stage in ("plot", "all"):
        render_event_study_figure(config_path=args.config)


if __name__ == "__main__":
    main()
