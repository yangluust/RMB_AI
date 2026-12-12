#!/usr/bin/env python3
"""HMM on daily fixing deviation (FD): policy-stress state comparison.

Transfers the earlier FD-HMM work (policy-stress regime) into the state-table
framework and runs the same five forecast-behaviour outcomes used for the
quarterly-vol, lag-20-vol and market-HMM states.

Main state: 2-state HMM on daily FD, state-specific mean + variance, AR(1)
common coefficient; stress = high-variance/low-mean regime. Main classification:
lagged filtered P(stress) > 0.5 (real-time). Top-30%, smoothed and 3-state
variants are robustness.
"""
from __future__ import annotations

import importlib.util
import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.tsa.regime_switching.markov_autoregression import MarkovAutoregression

warnings.filterwarnings("ignore")

ROOT = Path("/Users/ianwang/Desktop/lumpy forecast CNY:USD Nov 2026")
BASE = ROOT / "state comparasion table HMM （daily FD）"
QVOL = ROOT / "state comparison table quaterly volatility"
HMMVOL = ROOT / "state comparasion table HMM （market return volatility） "
OUT = BASE / "output"
OUT.mkdir(parents=True, exist_ok=True)

spec = importlib.util.spec_from_file_location("qv", QVOL / "code/build_qvol_comparison.py")
qv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qv)


def load_fd() -> pd.DataFrame:
    fd = pd.read_csv(
        ROOT / "(preset)Cumulative Fixing Deviation between two adjustments/output/daily_fd_primary.csv",
        parse_dates=["fixing_date"], usecols=["fixing_date", "daily_fd_bp"],
    )
    fd = fd[(fd["fixing_date"] >= "2017-01-04") & (fd["fixing_date"] <= "2021-12-31")]
    fd = fd.dropna(subset=["daily_fd_bp"]).sort_values("fixing_date").reset_index(drop=True)
    return fd


def fit_fd_hmm(fd: pd.DataFrame, k: int = 2):
    y = fd["daily_fd_bp"].to_numpy(float)
    mod = MarkovAutoregression(y, k_regimes=k, order=1, trend="c",
                               switching_variance=True, switching_ar=False)
    res = mod.fit(search_reps=100, maxiter=1000, disp=False)
    names = list(res.model.param_names)
    sig = np.array([res.params[i] for i, n in enumerate(names) if n.startswith("sigma2")])
    const = np.array([res.params[i] for i, n in enumerate(names) if n.startswith("const")])
    stress = int(np.argmax(sig))
    dates = fd["fixing_date"].iloc[1:].to_numpy()
    fp = np.asarray(res.filtered_marginal_probabilities)[:, stress]
    sp = np.asarray(res.smoothed_marginal_probabilities)[:, stress]
    s = pd.DataFrame({"date": pd.to_datetime(dates), "p_stress_filtered": fp, "p_stress_smoothed": sp})
    lag = s["p_stress_filtered"].shift(1)
    s["fd_05"] = np.where(lag > 0.5, "high", "low")
    thr = float(lag.quantile(0.70))
    s["fd_30"] = np.where(lag > thr, "high", "low")
    s["fd_smoothed"] = np.where(s["p_stress_smoothed"] > 0.5, "high", "low")
    s.loc[lag.isna(), "fd_05"] = np.nan
    s.loc[lag.isna(), "fd_30"] = np.nan
    s.loc[s["p_stress_smoothed"].isna(), "fd_smoothed"] = np.nan
    diag = {
        "k_regimes": int(k), "order": 1, "loglik": float(res.llf),
        "bic": float(res.bic), "aic": float(res.aic),
        "param_names": names, "params": [float(x) for x in res.params],
        "sigma2": [float(x) for x in sig], "sd": [float(np.sqrt(x)) for x in sig],
        "const": [float(x) for x in const], "stress_state": stress,
        "expected_durations": [float(x) for x in np.atleast_1d(res.expected_durations)],
        "filtered_stress_mean": float(np.mean(fp)),
        "cut30": float(thr),
    }
    return s, diag


def add_lag20_and_existing(panel: pd.DataFrame) -> pd.DataFrame:
    qstate = pd.read_csv(QVOL / "output/state_daily.csv", parse_dates=["date"])
    qstate = qstate[["date", "rt_state2", "lag_state2", "state2_lag20"]]
    hstate = pd.read_csv(HMMVOL / "output/hmm_state_daily.csv", parse_dates=["date"])
    hstate = hstate[["date", "order0_05"]]
    hq = pd.read_csv(HMMVOL / "output/hmm_quarterly_state.csv")
    p = panel.merge(qstate, on="date", how="left", validate="many_to_one")
    p = p.merge(hstate, on="date", how="left", validate="many_to_one")
    p = p.merge(hq[["quarter", "hmm_q_top30"]], on="quarter", how="left", validate="many_to_one")
    return p


def slope_state(df: pd.DataFrame, col: str) -> dict:
    d = df.dropna(subset=["downward", "g_100bp", col]).copy()
    d = d[d[col].isin(["low", "high"])]
    d["high"] = (d[col] == "high").astype(float)
    d["g"] = d["g_100bp"].astype(float)
    X = pd.DataFrame({"g": d["g"], "high": d["high"], "g_x_high": d["g"] * d["high"]})
    m = qv.cluster_ols(d["downward"].astype(float).to_numpy(), X, d["date"])
    return {"high": float(m.params["g"] + m.params["g_x_high"]), "low": float(m.params["g"]),
            "diff": float(m.params["g_x_high"]), "se": float(m.bse["g_x_high"]),
            "p": float(m.pvalues["g_x_high"]), "n": int(len(d)),
            "n_high": int((d[col] == "high").sum()), "n_low": int((d[col] == "low").sum())}


def prep(panel: pd.DataFrame, cp: pd.Series):
    risk = panel[(~panel["first_report_on_panel_day"].astype(bool)) & panel["risk_set_observed"].astype(bool)].copy()
    risk["revision_event"] = risk["revision_event"].astype(float)
    rev = panel[(panel["revision_event"] == 1) & panel["revision_log_panel"].notna()].copy()
    rev["abs_size_bp"] = rev["revision_log_panel"].abs() * 1e4
    tc = panel[["target_fixing_date"]].drop_duplicates().copy()
    tc["target_cp"] = tc["target_fixing_date"].map(cp)
    panel = panel.merge(tc, on="target_fixing_date", how="left", validate="many_to_one")
    acc = panel[panel["forecast_log"].notna() & panel["target_cp"].notna()].copy()
    acc["sq_error_bp2"] = ((acc["forecast_log"] - np.log(acc["target_cp"])) * 1e4) ** 2
    dis = (panel[panel["forecast_log"].notna()]
           .groupby(["date", "target_id"])["forecast_log"]
           .agg(disagreement_bp=lambda s: s.std(ddof=1) * 1e4, n_inst="size").reset_index())
    dis = dis[dis["n_inst"] >= 2]
    con = panel[panel["g_100bp"].notna() & panel["downward"].notna()]
    con = con[~con["first_report_on_panel_day"].astype(bool)].copy()
    return panel, risk, rev, acc, dis, con


def outcome_rows(dfs, cp, state_cols, sample_label):
    panel, risk, rev, acc, dis, con = dfs
    rows = []
    for label, col in state_cols.items():
        r = qv.binary_diff(risk, "revision_event", col, "risk set; first reports excluded")
        rows.append({**r, "outcome": "Revision Frequency", "state": label, "sample": sample_label})
        r = qv.binary_diff(rev, "abs_size_bp", col, "revision_event=1; abs(log revision) bp")
        rows.append({**r, "outcome": "Revision Size", "state": label, "sample": sample_label})
        a = acc.dropna(subset=[col]).copy(); a = a[a[col].isin(["low", "high"])]
        a["high"] = (a[col] == "high").astype(float)
        m = qv.cluster_ols(a["sq_error_bp2"].to_numpy(float), pd.DataFrame({"high": a["high"]}), a["date"])
        rmse = a.groupby(col)["sq_error_bp2"].mean().pow(0.5)
        rh, rl = float(rmse.get("high", np.nan)), float(rmse.get("low", np.nan))
        ms = float(m.bse.get("high", np.nan))
        rows.append({"outcome": "Forecast Accuracy", "state": label, "sample": sample_label,
                     "high": rh, "low": rl, "diff": rh - rl,
                     "se": ms / (2 * np.nanmean([rh, rl])) if np.isfinite(ms) else np.nan,
                     "p": np.nan, "n": int(len(a)),
                     "n_high": int((a[col] == "high").sum()), "n_low": int((a[col] == "low").sum()),
                     "note": "RMSE (bp); delta-method SE"})
        d = dis.dropna(subset=[col]).copy(); d = d[d[col].isin(["low", "high"])]
        rows.append({**qv.binary_diff(d, "disagreement_bp", col, "date x target cells, >=2 institutions"),
                     "outcome": "Forecast Disagreement", "state": label, "sample": sample_label})
        rows.append({**slope_state(con, col), "outcome": "Consensus Alignment", "state": label,
                     "sample": sample_label, "note": "slope downward on g_100bp; high-low interaction"})
    return rows


def main() -> None:
    panel, daily, cp = qv.load_panel()
    fd = load_fd()
    fds, diag = fit_fd_hmm(fd, 2)
    fds.to_csv(OUT / "fd_hmm_state_daily.csv", index=False)
    (OUT / "fd_hmm_diagnostics.json").write_text(json.dumps(diag, indent=1))
    # validate against prior smoothed probability
    prior = pd.read_csv(BASE / "prior_work/hmm_raw_k2_switch_mean_var_p.csv", parse_dates=["date"])
    val = fds.merge(prior, on="date", how="inner")
    corr = float(val["p_stress_smoothed"].corr(val["p_low"])) if len(val) else np.nan
    print(f"FD HMM: BIC={diag['bic']:.2f}, stress sd={diag['sd'][diag['stress_state']]:.3f}, "
          f"calm sd={diag['sd'][1-diag['stress_state']]:.3f}, corr with prior smoothed={corr:.3f}")

    p = panel.merge(fds[["date", "p_stress_filtered", "p_stress_smoothed", "fd_05", "fd_30", "fd_smoothed"]],
                    on="date", how="left", validate="many_to_one")
    p = add_lag20_and_existing(p)
    p17 = p[p["date"] >= "2017-01-04"].copy()
    dfs = prep(p17, cp)
    p17, risk, rev, acc, dis, con = dfs
    dis = dis.merge(p17[["date", "fd_05", "fd_30", "fd_smoothed", "rt_state2", "state2_lag20", "order0_05", "hmm_q_top30"]]
                    .drop_duplicates("date"), on="date", how="left")
    dfs = (p17, risk, rev, acc, dis, con)

    fd_cols = {
        "FD-HMM lagged filtered p>0.5 (main)": "fd_05",
        "FD-HMM lagged filtered top30%": "fd_30",
        "FD-HMM smoothed p>0.5": "fd_smoothed",
    }
    other_cols = {
        "Quarterly vol 2-state (real-time)": "rt_state2",
        "Lag-20 vol 2-state": "state2_lag20",
        "HMM market vol (daily p>0.5)": "order0_05",
        "HMM market vol (quarterly top30%)": "hmm_q_top30",
        "FD-HMM lagged filtered p>0.5 (main)": "fd_05",
    }
    rows = outcome_rows(dfs, cp, fd_cols, "FD-HMM sample 2017-2021")
    rows += outcome_rows(dfs, cp, other_cols, "common 2017-2021")
    tab = pd.DataFrame(rows)
    tab.to_csv(OUT / "comparison_table_fdhmm_long.csv", index=False)

    def f(v, d=1):
        return "" if pd.isna(v) else f"{v:.{d}f}"
    order = ["Revision Frequency", "Revision Size", "Forecast Accuracy", "Forecast Disagreement", "Consensus Alignment"]
    lines = ["# HMM on daily fixing deviation (FD): policy-stress state comparison", "",
             "Prior FD-HMM work is transferred to `prior_work/`. This folder reruns the same five outcomes as the other state tables.",
             "", "## Model", "",
             f"2-state HMM on daily FD, AR(1), state-specific mean+variance, 2017-2021. "
             f"stress = high-variance regime: sd={diag['sd'][diag['stress_state']]:.3f} bp, calm sd={diag['sd'][1-diag['stress_state']]:.3f} bp; "
             f"BIC={diag['bic']:.2f}, AIC={diag['aic']:.2f}, durations={diag['expected_durations']}, "
             f"stress prob mean={diag['filtered_stress_mean']:.3f}.", "",
             "## A. FD-HMM variants (2017-2021)", "",
             "| Outcome | Variant | high | low | high−low (SE) | N |", "|---|---|---:|---:|---:|---:|"]
    for oc in order:
        for _, r in tab[(tab.outcome == oc) & (tab["sample"] == "FD-HMM sample 2017-2021")].iterrows():
            mult, nd = (100.0, 2) if oc == "Revision Frequency" else ((1.0, 4) if oc == "Consensus Alignment" else (1.0, 1))
            lines.append(f"| {oc} | {r['state']} | {f(mult*r['high'], nd)} | {f(mult*r['low'], nd)} | "
                         f"{f(mult*r['diff'], nd)} ({f(mult*r['se'], nd)}) | {int(r['n'])} |")
    lines += ["", "## B. Four-state comparison on common 2017-2021 sample", "",
              "| Outcome | Quarterly vol | Lag-20 vol | HMM market vol (daily) | HMM market vol (quarterly) | FD-HMM (main) |",
              "|---|---:|---:|---:|---:|---:|"]
    for oc in order:
        sub = tab[(tab.outcome == oc) & (tab["sample"] == "common 2017-2021")]
        vals = []
        for state in ["Quarterly vol 2-state (real-time)", "Lag-20 vol 2-state",
                      "HMM market vol (daily p>0.5)", "HMM market vol (quarterly top30%)",
                      "FD-HMM lagged filtered p>0.5 (main)"]:
            r = sub[sub["state"] == state].iloc[0]
            mult, nd = (100.0, 2) if oc == "Revision Frequency" else ((1.0, 4) if oc == "Consensus Alignment" else (1.0, 1))
            vals.append(f"{f(mult*r['diff'], nd)} ({f(mult*r['se'], nd)})")
        lines.append(f"| {oc} | " + " | ".join(vals) + " |")
    lines += ["", "Notes: FD-HMM main state uses lagged filtered P(stress)>0.5; top30% and smoothed are robustness. "
              "Stress = high-variance/low-mean FD regime (policy deviation). Common sample is 2017-2021 because daily FD starts in 2017. "
              "Descriptive associations only; FD-HMM is not a market-volatility state."]
    (BASE / "comparison_table_fdhmm.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    (OUT / "metadata.json").write_text(json.dumps({
        "fd_hmm": diag, "prior_smoothed_corr": corr,
        "panel_rows": int(len(p17)), "risk_rows": int(len(risk)),
        "revisions": int(len(rev)), "accuracy_rows": int(len(acc)),
        "disagreement_cells": int(len(dis)), "consensus_rows": int(len(con)),
        "sample": "2017-01-04 to 2021-12-31",
        "limitations": [
            "FD starts in 2017; common sample is 2017-2021, not 2016-2021.",
            "FD-HMM is a policy-deviation state, not market volatility; it may be mechanically related to revision behaviour.",
            "Smoothed probabilities use future information; main uses lagged filtered p>0.5.",
            "Gaussian emission and full-sample parameter estimation; rolling/expanding estimation is a later robustness.",
            "Descriptive associations only; no causal interpretation.",
        ],
    }, indent=1))


if __name__ == "__main__":
    main()
