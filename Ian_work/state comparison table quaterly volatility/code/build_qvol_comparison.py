#!/usr/bin/env python3
"""Quarterly FX-volatility state comparison table.

Builds two state families, each in a "real-time" and a "lag" version:
  - 2-state: top 30% of quarters by realized FX volatility = high, else low
  - 3-state: q25/q75 = low/mid/high (robustness)
Then summarises five forecast-behaviour outcomes across states:
  Revision Frequency, Revision Size, Forecast Accuracy,
  Forecast Disagreement, Consensus Alignment.

Real-time state at observation date t: realised volatility of the current
calendar quarter up to t-1 (at least MIN_QTD daily returns; otherwise the
previous quarter's label is used). Lag state: previous calendar quarter's
full-quarter label. Thresholds are computed from full-quarter realised
volatilities, so the real-time version is "real-time measurement, full-sample
cutoff"; documented as a limitation.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = Path("/Users/ianwang/Desktop/lumpy forecast CNY:USD Nov 2026")
BASE = ROOT / "state comparison table quaterly volatility"
OUT = BASE / "output"
OUT.mkdir(parents=True, exist_ok=True)

CONS = (ROOT / "state comparison table 20 day rolling/Replica of Issac‘s 2.5——Prediction influenced by volatility"
        / "Consensus Alignment/output/consensus_alignment_panel_h252.csv.gz")
FE = ROOT / "Fixed Effects: institution, quarter and horizon/output/behavior_fe_panel_h252.csv.gz"

TOP_SHARE = 0.30
MIN_QTD = 10


def load_panel() -> tuple[pd.DataFrame, pd.DataFrame, pd.Series]:
    panel = pd.read_csv(CONS, low_memory=False)
    panel["date"] = pd.to_datetime(panel["date"])
    panel["target_fixing_date"] = pd.to_datetime(panel["target_fixing_date"], errors="coerce")
    panel["quarter"] = panel["date"].dt.to_period("Q").astype(str)
    fe = pd.read_csv(FE, usecols=["date", "px_close_1d_log_change", "central_parity_usdcny"], low_memory=False)
    fe["date"] = pd.to_datetime(fe["date"])
    daily = (fe.groupby("date", as_index=True)
             .agg(ret=("px_close_1d_log_change", "first"), cp=("central_parity_usdcny", "first"))
             .sort_index())
    daily = daily.dropna(subset=["ret"])
    cp = daily["cp"].dropna()
    return panel, daily, cp


def quarter_vol(daily: pd.DataFrame) -> pd.DataFrame:
    d = daily.copy()
    d["quarter"] = d.index.to_period("Q").astype(str)
    q = d.groupby("quarter")["ret"].agg(full_vol_bp=lambda s: s.std(ddof=1) * 1e4,
                                         n_days="size").reset_index()
    q = q.sort_values("quarter").reset_index(drop=True)
    n = len(q)
    k = max(1, int(round(TOP_SHARE * n)))
    q["rank_high"] = q["full_vol_bp"].rank(ascending=False, method="first").astype(int)
    q["state2"] = np.where(q["rank_high"] <= k, "high", "low")
    q25, q75 = q["full_vol_bp"].quantile([0.25, 0.75])
    q["state3"] = np.select([q["full_vol_bp"] <= q25, q["full_vol_bp"] > q75], ["low", "high"], default="mid")
    q.attrs["cut2"] = float(q.loc[q["state2"] == "high", "full_vol_bp"].min())
    q.attrs["q25"] = float(q25)
    q.attrs["q75"] = float(q75)
    q.attrs["k_high"] = int(k)
    return q


def daily_states(daily: pd.DataFrame, q: pd.DataFrame) -> pd.DataFrame:
    d = daily.copy()
    d["quarter"] = d.index.to_period("Q").astype(str)
    # cumulative counts/sums within quarter, excluding the current date's return
    d["n_all"] = d.groupby("quarter")["ret"].cumcount() + 1
    d["cum_sum"] = d.groupby("quarter")["ret"].cumsum()
    d["cum_sq"] = d.groupby("quarter")["ret"].transform(lambda s: (s ** 2).cumsum())
    d["n_prev"] = d["n_all"] - 1
    d["sum_prev"] = d["cum_sum"] - d["ret"]
    d["sq_prev"] = d["cum_sq"] - d["ret"] ** 2
    d["qtd_vol_bp"] = np.nan
    ok = d["n_prev"] >= 2
    var = (d.loc[ok, "sq_prev"] - d.loc[ok, "sum_prev"] ** 2 / d.loc[ok, "n_prev"]) / (d.loc[ok, "n_prev"] - 1)
    d.loc[ok, "qtd_vol_bp"] = np.sqrt(var.clip(lower=0)) * 1e4
    d["qtd_vol_bp"] = d["qtd_vol_bp"].where(d["n_prev"] >= MIN_QTD)

    q_sorted = q.sort_values("quarter").reset_index(drop=True)
    prev = q_sorted[["quarter", "state2", "state3"]].copy()
    prev["next_quarter"] = prev["quarter"].shift(-1)
    prev = prev.rename(columns={"state2": "lag_state2", "state3": "lag_state3"})
    prev = prev.dropna(subset=["next_quarter"]).set_index("next_quarter")
    d["lag_state2"] = d["quarter"].map(prev["lag_state2"])
    d["lag_state3"] = d["quarter"].map(prev["lag_state3"])

    cut2, q25, q75 = q.attrs["cut2"], q.attrs["q25"], q.attrs["q75"]
    d["rt_state2"] = np.where(d["qtd_vol_bp"].isna(), d["lag_state2"],
                              np.where(d["qtd_vol_bp"] > cut2, "high", "low"))
    d["rt_state3"] = np.select(
        [d["qtd_vol_bp"].isna(), d["qtd_vol_bp"] <= q25, d["qtd_vol_bp"] > q75],
        [d["lag_state3"], "low", "high"], default="mid")
    return d.reset_index()[["date", "quarter", "qtd_vol_bp", "n_prev",
                            "rt_state2", "lag_state2", "rt_state3", "lag_state3"]]


def add_states(panel: pd.DataFrame, ds: pd.DataFrame) -> pd.DataFrame:
    cols = ["date", "rt_state2", "lag_state2", "rt_state3", "lag_state3", "state2_lag20"]
    return panel.merge(ds[cols], on="date", how="left", validate="many_to_one")


def cluster_ols(y: np.ndarray, X: pd.DataFrame, groups: pd.Series):
    X = sm.add_constant(X, has_constant="add")
    model = sm.OLS(y, X, missing="drop").fit(cov_type="cluster", cov_kwds={"groups": groups})
    return model


def binary_diff(df: pd.DataFrame, outcome: str, state_col: str, sample_note: str) -> dict:
    d = df.dropna(subset=[outcome, state_col]).copy()
    d = d[d[state_col].isin(["low", "high"])]
    if d.empty:
        return {}
    d["high"] = (d[state_col] == "high").astype(float)
    model = cluster_ols(d[outcome].to_numpy(float), pd.DataFrame({"high": d["high"]}), d["date"])
    means = d.groupby(state_col)[outcome].mean()
    return {"high": float(means.get("high", np.nan)), "low": float(means.get("low", np.nan)),
            "diff": float(model.params.get("high", np.nan)),
            "se": float(model.bse.get("high", np.nan)),
            "p": float(model.pvalues.get("high", np.nan)),
            "n": int(len(d)), "n_high": int((d[state_col] == "high").sum()),
            "n_low": int((d[state_col] == "low").sum()), "note": sample_note}


def three_means(df: pd.DataFrame, outcome: str, state_col: str, sample_note: str) -> dict:
    d = df.dropna(subset=[outcome, state_col]).copy()
    d = d[d[state_col].isin(["low", "mid", "high"])]
    if d.empty:
        return {}
    out = {"n": int(len(d)), "note": sample_note}
    for s in ["low", "mid", "high"]:
        out[s] = float(d.loc[d[state_col] == s, outcome].mean())
        out[f"n_{s}"] = int((d[state_col] == s).sum())
    return out


def main() -> None:
    panel, daily, cp = load_panel()
    q = quarter_vol(daily)
    # keep only quarters represented in the forecast panel (2016Q1–2021Q4)
    q = q[q["quarter"].isin(set(panel["quarter"]))].reset_index(drop=True)
    n = len(q)
    k = max(1, int(round(TOP_SHARE * n)))
    q["rank_high"] = q["full_vol_bp"].rank(ascending=False, method="first").astype(int)
    q["state2"] = np.where(q["rank_high"] <= k, "high", "low")
    q25, q75 = q["full_vol_bp"].quantile([0.25, 0.75])
    q["state3"] = np.select([q["full_vol_bp"] <= q25, q["full_vol_bp"] > q75], ["low", "high"], default="mid")
    q.attrs["cut2"] = float(q.loc[q["state2"] == "high", "full_vol_bp"].min())
    q.attrs["q25"] = float(q25)
    q.attrs["q75"] = float(q75)
    q.attrs["k_high"] = int(k)
    # lag-20 volatility 2-state, quarter-level (comparison benchmark)
    lag = (panel[["date", "quarter", "px_close_1d_volatility_20d_lag1_fixing_day"]]
           .drop_duplicates("date").dropna())
    lag_q = lag.groupby("quarter")["px_close_1d_volatility_20d_lag1_fixing_day"].mean().mul(1e4).rename("lag20_mean_bp")
    q = q.merge(lag_q, left_on="quarter", right_index=True, how="left")
    lk = max(1, int(round(TOP_SHARE * q["lag20_mean_bp"].notna().sum())))
    q["state2_lag20"] = np.where(q["lag20_mean_bp"].rank(ascending=False, method="first") <= lk, "high", "low")
    q.attrs["lag20_k"] = int(lk)
    q.attrs["lag20_cut"] = float(q.loc[q["state2_lag20"] == "high", "lag20_mean_bp"].min())
    q.attrs["cut2"] = float(q.loc[q["state2"] == "high", "full_vol_bp"].min())
    q.attrs["q25"] = float(q["full_vol_bp"].quantile(0.25))
    q.attrs["q75"] = float(q["full_vol_bp"].quantile(0.75))
    q.attrs["k_high"] = int(k)
    q.to_csv(OUT / "state_quarters.csv", index=False)
    ds = daily_states(daily, q)
    ds = ds.merge(q[["quarter", "state2_lag20", "lag20_mean_bp"]], on="quarter", how="left")
    ds = ds[ds["date"].isin(set(panel["date"]))].copy()
    ds.to_csv(OUT / "state_daily.csv", index=False)
    p = add_states(panel, ds)

    # ---------------- outcomes
    risk = p[(~p["first_report_on_panel_day"].astype(bool)) & p["risk_set_observed"].astype(bool)].copy()
    risk["revision_event"] = risk["revision_event"].astype(float)

    rev = p[(p["revision_event"] == 1) & p["revision_log_panel"].notna()].copy()
    rev["abs_size_bp"] = rev["revision_log_panel"].abs() * 1e4

    # accuracy: target fixing map
    target_cp = p[["target_fixing_date"]].drop_duplicates().copy()
    target_cp["target_cp"] = target_cp["target_fixing_date"].map(cp)
    p = p.merge(target_cp, on="target_fixing_date", how="left", validate="many_to_one")
    acc = p[p["forecast_log"].notna() & p["target_cp"].notna()].copy()
    acc["sq_error_bp2"] = ((acc["forecast_log"] - np.log(acc["target_cp"])) * 1e4) ** 2

    # disagreement: cross-sectional SD within date x target
    dis = (p[p["forecast_log"].notna()]
           .groupby(["date", "target_id"])["forecast_log"]
           .agg(disagreement_bp=lambda s: s.std(ddof=1) * 1e4, n_inst="size")
           .reset_index())
    dis = dis[dis["n_inst"] >= 2].merge(ds[["date", "rt_state2", "lag_state2", "rt_state3", "lag_state3", "state2_lag20"]],
                                        on="date", how="left")

    # consensus: downward on signed gap, by state, cluster by date
    con = p[p["g_100bp"].notna() & p["downward"].notna()]
    con = con[~con["first_report_on_panel_day"].astype(bool)].copy()

    rows = []
    for timing, col2, col3 in [("real_time", "rt_state2", "rt_state3"),
                               ("lag", "lag_state2", "lag_state3")]:
        rows.append({"outcome": "Revision Frequency", "timing": timing, "states": 2,
                     **binary_diff(risk, "revision_event", col2, "risk set; first reports excluded")})
        rows.append({"outcome": "Revision Frequency", "timing": timing, "states": 3,
                     **three_means(risk, "revision_event", col3, "risk set; first reports excluded")})
        rows.append({"outcome": "Revision Frequency", "timing": "lag20_q", "states": 2,
                     **binary_diff(risk, "revision_event", "state2_lag20", "lag-20 vol 2-state, quarter-level")})
        rows.append({"outcome": "Revision Size", "timing": timing, "states": 2,
                     **binary_diff(rev, "abs_size_bp", col2, "revision_event=1; abs(log revision) bp")})
        rows.append({"outcome": "Revision Size", "timing": timing, "states": 3,
                     **three_means(rev, "abs_size_bp", col3, "revision_event=1; abs(log revision) bp")})
        rows.append({"outcome": "Revision Size", "timing": "lag20_q", "states": 2,
                     **binary_diff(rev, "abs_size_bp", "state2_lag20", "lag-20 vol 2-state, quarter-level")})
        # accuracy: compare squared error then report RMSE
        acc2 = acc.dropna(subset=[col2]).copy()
        acc2 = acc2[acc2[col2].isin(["low", "high"])]
        acc2["high"] = (acc2[col2] == "high").astype(float)
        m = cluster_ols(acc2["sq_error_bp2"].to_numpy(float), pd.DataFrame({"high": acc2["high"]}), acc2["date"])
        rmse = acc2.groupby(col2)["sq_error_bp2"].mean().pow(0.5)
        r_hi, r_lo = float(rmse.get("high", np.nan)), float(rmse.get("low", np.nan))
        mse_diff, mse_se = float(m.params.get("high", np.nan)), float(m.bse.get("high", np.nan))
        rmse_diff = r_hi - r_lo
        rmse_se = mse_se / (2.0 * np.nanmean([r_hi, r_lo])) if np.isfinite(mse_se) else np.nan
        rows.append({"outcome": "Forecast Accuracy", "timing": timing, "states": 2,
                     "high": r_hi, "low": r_lo, "diff": rmse_diff, "se": rmse_se,
                     "p": float(2 * sm.stats.stattools.stats.norm.sf(abs(rmse_diff / rmse_se))) if np.isfinite(rmse_se) and rmse_se > 0 else np.nan,
                     "n": int(len(acc2)),
                     "n_high": int((acc2[col2] == "high").sum()), "n_low": int((acc2[col2] == "low").sum()),
                     "note": "RMSE (bp); diff = RMSE_high - RMSE_low (SE via delta from MSE cluster SE)"})
        acc3 = acc.dropna(subset=[col3]).copy()
        acc3 = acc3[acc3[col3].isin(["low", "mid", "high"])]
        out = {"n": int(len(acc3)), "note": "RMSE (bp)"}
        for s in ["low", "mid", "high"]:
            out[s] = float(np.sqrt(acc3.loc[acc3[col3] == s, "sq_error_bp2"].mean()))
            out[f"n_{s}"] = int((acc3[col3] == s).sum())
        rows.append({"outcome": "Forecast Accuracy", "timing": timing, "states": 3, **out})
        # lag20 accuracy
        al = acc.dropna(subset=["state2_lag20"]).copy()
        al = al[al["state2_lag20"].isin(["low", "high"])]
        al["high"] = (al["state2_lag20"] == "high").astype(float)
        ma = cluster_ols(al["sq_error_bp2"].to_numpy(float), pd.DataFrame({"high": al["high"]}), al["date"])
        rml = al.groupby("state2_lag20")["sq_error_bp2"].mean().pow(0.5)
        rh, rl = float(rml.get("high", np.nan)), float(rml.get("low", np.nan))
        md, ms = float(ma.params.get("high", np.nan)), float(ma.bse.get("high", np.nan))
        rs = ms / (2.0 * np.nanmean([rh, rl])) if np.isfinite(ms) else np.nan
        rows.append({"outcome": "Forecast Accuracy", "timing": "lag20_q", "states": 2,
                     "high": rh, "low": rl, "diff": rh - rl, "se": rs, "p": np.nan,
                     "n": int(len(al)), "n_high": int((al["state2_lag20"] == "high").sum()),
                     "n_low": int((al["state2_lag20"] == "low").sum()),
                     "note": "lag-20 vol 2-state, quarter-level; RMSE diff (delta SE)"})
        rows.append({"outcome": "Forecast Disagreement", "timing": timing, "states": 2,
                     **binary_diff(dis, "disagreement_bp", col2, "date x target cells, >=2 institutions")})
        rows.append({"outcome": "Forecast Disagreement", "timing": timing, "states": 3,
                     **three_means(dis, "disagreement_bp", col3, "date x target cells, >=2 institutions")})
        rows.append({"outcome": "Forecast Disagreement", "timing": "lag20_q", "states": 2,
                     **binary_diff(dis, "disagreement_bp", "state2_lag20", "lag-20 vol 2-state, quarter-level")})

        # consensus slopes: downward ~ g * state, cluster by date
        c = con.dropna(subset=[col2]).copy()
        c = c[c[col2].isin(["low", "high"])]
        c["high"] = (c[col2] == "high").astype(float)
        c["g"] = c["g_100bp"].astype(float)
        X = pd.DataFrame({"g": c["g"], "high": c["high"], "g_x_high": c["g"] * c["high"]})
        m = cluster_ols(c["downward"].astype(float).to_numpy(), X, c["date"])
        slope_low = float(m.params["g"]); slope_high = float(m.params["g"] + m.params["g_x_high"])
        rows.append({"outcome": "Consensus Alignment", "timing": timing, "states": 2,
                     "high": slope_high, "low": slope_low, "diff": float(m.params["g_x_high"]),
                     "se": float(m.bse["g_x_high"]), "p": float(m.pvalues["g_x_high"]),
                     "n": int(len(c)), "n_high": int((c[col2] == "high").sum()),
                     "n_low": int((c[col2] == "low").sum()),
                     "note": "slope of downward revision on g_100bp; diff = high-low"})
        c3 = con.dropna(subset=[col3]).copy()
        c3 = c3[c3[col3].isin(["low", "mid", "high"])]
        c3["g"] = c3["g_100bp"].astype(float)
        X = pd.DataFrame({"g": c3["g"].to_numpy()})
        for s in ["mid", "high"]:
            X[f"s_{s}"] = (c3[col3] == s).astype(float).to_numpy()
            X[f"g_x_{s}"] = X["g"].to_numpy() * X[f"s_{s}"].to_numpy()
        m = cluster_ols(c3["downward"].astype(float).to_numpy(), X, c3["date"])
        base = float(m.params["g"])
        out = {"n": int(len(c3)), "note": "slope of downward revision on g_100bp by state"}
        for s, term in [("low", None), ("mid", "g_x_mid"), ("high", "g_x_high")]:
            out[s] = base if term is None else base + float(m.params[term])
            out[f"n_{s}"] = int((c3[col3] == s).sum())
        rows.append({"outcome": "Consensus Alignment", "timing": timing, "states": 3, **out})
        cl = con.dropna(subset=["state2_lag20"]).copy()
        cl = cl[cl["state2_lag20"].isin(["low", "high"])]
        cl["high"] = (cl["state2_lag20"] == "high").astype(float)
        cl["g"] = cl["g_100bp"].astype(float)
        Xl = pd.DataFrame({"g": cl["g"], "high": cl["high"], "g_x_high": cl["g"] * cl["high"]})
        ml = cluster_ols(cl["downward"].astype(float).to_numpy(), Xl, cl["date"])
        rows.append({"outcome": "Consensus Alignment", "timing": "lag20_q", "states": 2,
                     "high": float(ml.params["g"] + ml.params["g_x_high"]), "low": float(ml.params["g"]),
                     "diff": float(ml.params["g_x_high"]), "se": float(ml.bse["g_x_high"]),
                     "p": float(ml.pvalues["g_x_high"]), "n": int(len(cl)),
                     "n_high": int((cl["state2_lag20"] == "high").sum()),
                     "n_low": int((cl["state2_lag20"] == "low").sum()),
                     "note": "lag-20 vol 2-state, quarter-level; slope of downward on g_100bp"})

    tab = pd.DataFrame(rows).drop_duplicates(subset=["outcome", "timing", "states"], keep="first")
    # order
    order = ["Revision Frequency", "Revision Size", "Forecast Accuracy", "Forecast Disagreement", "Consensus Alignment"]
    tab["outcome"] = pd.Categorical(tab["outcome"], categories=order, ordered=True)
    tab = tab.sort_values(["outcome", "states", "timing"], kind="stable")
    tab.to_csv(OUT / "comparison_table_long.csv", index=False)

    # compact markdown table for 2-state and 3-state
    def scale_cost(oc):
        if oc == "Revision Frequency":
            return 100.0, 2
        if oc == "Consensus Alignment":
            return 1.0, 4
        return 1.0, 1

    def fmt(v, d=2, mult=1.0):
        return "" if pd.isna(v) else f"{mult*v:.{d}f}"
    lines = ["# Quarterly FX volatility state comparison (first version)", "",
             f"2-state top-30% cutoff: {q.attrs['cut2']:.2f} bp; k_high={q.attrs['k_high']} of {len(q)} quarters.",
             f"3-state q25/q75: {q.attrs['q25']:.2f} / {q.attrs['q75']:.2f} bp.", "",
             "| Outcome | Timing | 2-state high | 2-state low | high−low (SE) | N | 3-state low | 3-state mid | 3-state high | N |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for oc in order:
        for timing in ["real_time", "lag"]:
            r2 = tab[(tab.outcome == oc) & (tab.timing == timing) & (tab.states == 2)]
            r3 = tab[(tab.outcome == oc) & (tab.timing == timing) & (tab.states == 3)]
            if r2.empty or r3.empty:
                continue
            r2 = r2.iloc[0]; r3 = r3.iloc[0]
            mult, nd = scale_cost(oc)
            lines.append(f"| {oc} | {timing} | {fmt(r2.get('high'), nd, mult)} | {fmt(r2.get('low'), nd, mult)} | "
                         f"{fmt(r2.get('diff'), nd, mult)} ({fmt(r2.get('se'), nd, mult)}) | {int(r2['n'])} | "
                         f"{fmt(r3.get('low'), nd, mult)} | {fmt(r3.get('mid'), nd, mult)} | {fmt(r3.get('high'), nd, mult)} | {int(r3['n'])} |")
    lines += ["", "### Lag-20 volatility 2-state (quarter-level benchmark)", "",
              "| Outcome | high | low | high−low (SE) | N |", "|---|---:|---:|---:|---:|"]
    for oc in order:
        r = tab[(tab.outcome == oc) & (tab.timing == "lag20_q") & (tab.states == 2)]
        if r.empty:
            continue
        r = r.iloc[0]
        mult, nd = scale_cost(oc)
        lines.append(f"| {oc} | {fmt(r.get('high'), nd, mult)} | {fmt(r.get('low'), nd, mult)} | "
                     f"{fmt(r.get('diff'), nd, mult)} ({fmt(r.get('se'), nd, mult)}) | {int(r['n'])} |")
    # overlap/correlation diagnostics
    lag_hi = set(q.loc[q["state2_lag20"] == "high", "quarter"])
    q_hi = set(q.loc[q["state2"] == "high", "quarter"])
    corr = float(q["full_vol_bp"].corr(q["lag20_mean_bp"]))
    lines += ["", f"State overlap: quarter-vol high {len(q_hi)} quarters, lag-20 high {len(lag_hi)} quarters, "
              f"overlap {len(q_hi & lag_hi)}; quarter correlation = {corr:.3f}.",
              f"lag-20 2-state cutoff = {q.attrs['lag20_cut']:.2f} bp (quarter-mean lag-20 vol); k_high = {q.attrs['lag20_k']} of {len(q)}."]
    lines += ["", "Notes: Frequency = revision probability; Size = mean abs revision (bp); "
              "Accuracy = RMSE (bp); Disagreement = mean cross-sectional SD (bp); "
              "Consensus = slope of downward revision on g_100bp. "
              "Real-time state uses current-quarter-to-date volatility (min 10 daily returns, else lag). "
              "Lag state uses previous quarter's full-quarter label. Thresholds are full-sample; "
              "descriptive associations only, no causal interpretation."]
    (BASE / "comparison_table.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    meta = {
        "panel_rows": int(len(p)), "risk_rows": int(len(risk)), "revisions": int(len(rev)),
        "accuracy_rows": int(len(acc)), "disagreement_cells": int(len(dis)),
        "consensus_rows": int(len(con)),
        "quarters": int(len(q)), "k_high": int(q.attrs["k_high"]),
        "cut2_bp": float(q.attrs["cut2"]), "q25_bp": float(q.attrs["q25"]), "q75_bp": float(q.attrs["q75"]),
        "top_share": TOP_SHARE, "min_qtd": MIN_QTD,
        "lag20_cut_bp": float(q.attrs["lag20_cut"]), "lag20_k_high": int(q.attrs["lag20_k"]),
        "lag20_quarter_corr": float(q["full_vol_bp"].corr(q["lag20_mean_bp"])),
        "overlap_high_quarters": int(len(set(q.loc[q["state2"] == "high", "quarter"]) & set(q.loc[q["state2_lag20"] == "high", "quarter"]))),
        "state_quarter_table": "output/state_quarters.csv", "state_daily_table": "output/state_daily.csv",
        "comparison_long": "output/comparison_table_long.csv", "comparison_md": "comparison_table.md",
        "limitations": [
            "Real-time state uses current-quarter-to-date volatility but full-sample thresholds; expanding/rolling cutoffs are a robustness check.",
            "Lag state for 2016Q1 is undefined (no previous quarter in the sample); lag rows exclude it.",
            "Quarterly state is measured at observation date, not target quarter; target-quarter alignment is a later robustness extension.",
            "Outcomes are descriptive; no causal interpretation.",
            "Frequency/Size use first reports excluded; Accuracy uses target fixing map; Disagreement requires >=2 institutions.",
        ],
    }
    (OUT / "metadata.json").write_text(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
