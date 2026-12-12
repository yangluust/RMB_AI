#!/usr/bin/env python3
"""HMM market-return-volatility state comparison.

Order 0 (MarkovRegression, state-specific mean+variance) is the main model;
order 1 with a common AR coefficient is the robustness model.
State is the HMM high-variance regime; main classification uses the lagged
filtered probability > 0.5 (real-time). Top-30% probability and smoothed
probabilities are robustness variants.
"""
from __future__ import annotations

import importlib.util
import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.tsa.regime_switching.markov_autoregression import MarkovAutoregression
from statsmodels.tsa.regime_switching.markov_regression import MarkovRegression

warnings.filterwarnings("ignore")

ROOT = Path("/Users/ianwang/Desktop/lumpy forecast CNY:USD Nov 2026")
BASE = ROOT / "state comparasion table HMM （market return volatility） "
QVOL = ROOT / "state comparison table quaterly volatility"
OUT = BASE / "output"
OUT.mkdir(parents=True, exist_ok=True)

spec = importlib.util.spec_from_file_location("qv", QVOL / "code/build_qvol_comparison.py")
qv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qv)


def fit_models(daily: pd.DataFrame) -> dict:
    r = daily["ret"].to_numpy(float) * 100.0
    dates = daily.index
    out = {}
    m0 = MarkovRegression(r, k_regimes=2, trend="c", switching_variance=True)
    r0 = m0.fit(search_reps=100, maxiter=1000, disp=False)
    sig_idx = [i for i, n in enumerate(r0.model.param_names) if n.startswith("sigma2")]
    hi0 = int(np.argmax(r0.params[sig_idx]))
    out["order0"] = {"res": r0, "high": hi0, "dates": dates}
    m1 = MarkovAutoregression(r, k_regimes=2, order=1, trend="c", switching_variance=True, switching_ar=False)
    r1 = m1.fit(search_reps=100, maxiter=1000, disp=False)
    sig_idx = [i for i, n in enumerate(r1.model.param_names) if n.startswith("sigma2")]
    hi1 = int(np.argmax(r1.params[sig_idx]))
    out["order1"] = {"res": r1, "high": hi1, "dates": dates[1:]}
    return out


def hmm_frame(fit: dict, name: str) -> pd.DataFrame:
    res, hi, dates = fit["res"], fit["high"], fit["dates"]
    fp = np.asarray(res.filtered_marginal_probabilities)[:, hi]
    sp = np.asarray(res.smoothed_marginal_probabilities)[:, hi]
    s = pd.DataFrame({"date": dates, "p_high_filtered": fp, "p_high_smoothed": sp}).set_index("date")
    lag = s["p_high_filtered"].shift(1)
    s[f"{name}_05"] = np.where(lag > 0.5, "high", "low")
    thr = float(lag.quantile(0.70))
    s[f"{name}_30"] = np.where(lag > thr, "high", "low")
    s[f"{name}_smoothed"] = np.where(s["p_high_smoothed"] > 0.5, "high", "low")
    s.loc[lag.isna(), f"{name}_05"] = np.nan
    s.loc[lag.isna(), f"{name}_30"] = np.nan
    s.loc[s["p_high_smoothed"].isna(), f"{name}_smoothed"] = np.nan
    s.attrs["cut30"] = thr
    return s


def prep_outcomes(panel: pd.DataFrame, daily: pd.DataFrame, cp: pd.Series):
    risk = panel[(~panel["first_report_on_panel_day"].astype(bool)) & panel["risk_set_observed"].astype(bool)].copy()
    risk["revision_event"] = risk["revision_event"].astype(float)
    rev = panel[(panel["revision_event"] == 1) & panel["revision_log_panel"].notna()].copy()
    rev["abs_size_bp"] = rev["revision_log_panel"].abs() * 1e4
    target_cp = panel[["target_fixing_date"]].drop_duplicates().copy()
    target_cp["target_cp"] = target_cp["target_fixing_date"].map(cp)
    panel = panel.merge(target_cp, on="target_fixing_date", how="left", validate="many_to_one")
    acc = panel[panel["forecast_log"].notna() & panel["target_cp"].notna()].copy()
    acc["sq_error_bp2"] = ((acc["forecast_log"] - np.log(acc["target_cp"])) * 1e4) ** 2
    dis = (panel[panel["forecast_log"].notna()]
           .groupby(["date", "target_id"])["forecast_log"]
           .agg(disagreement_bp=lambda s: s.std(ddof=1) * 1e4, n_inst="size").reset_index())
    dis = dis[dis["n_inst"] >= 2]
    con = panel[panel["g_100bp"].notna() & panel["downward"].notna()]
    con = con[~con["first_report_on_panel_day"].astype(bool)].copy()
    return panel, risk, rev, acc, dis, con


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


def main() -> None:
    panel, daily, cp = qv.load_panel()
    fits = fit_models(daily)
    frames = {}
    diag = {}
    for name, fit in fits.items():
        res = fit["res"]
        frames[name] = hmm_frame(fit, name)
        sig = [float(res.params[i]) for i, n in enumerate(res.model.param_names) if n.startswith("sigma2")]
        const = [float(res.params[i]) for i, n in enumerate(res.model.param_names) if n.startswith("const")]
        diag[name] = {
            "k_regimes": 2, "order": 0 if name == "order0" else 1,
            "loglik": float(res.llf), "bic": float(res.bic), "aic": float(res.aic),
            "param_names": list(res.model.param_names),
            "params": [float(x) for x in res.params],
            "sigma2": sig, "sd": [float(np.sqrt(x)) for x in sig],
            "const": const, "high_state": int(fit["high"]),
            "expected_durations": [float(x) for x in np.atleast_1d(res.expected_durations)],
            "filtered_high_mean": float(np.mean(np.asarray(res.filtered_marginal_probabilities)[:, fit["high"]])),
            "cut30": float(frames[name].attrs["cut30"]),
        }
    (OUT / "hmm_fit_diagnostics.json").write_text(json.dumps(diag, indent=1))
    frames["order0"].to_csv(OUT / "hmm_state_daily.csv")

    # quarterly-aggregated HMM state (to compare with the paper-style quarterly state)
    ph = frames["order0"].reset_index()[["date", "p_high_filtered"]].copy()
    ph["quarter"] = ph["date"].dt.to_period("Q").astype(str)
    qmean = ph.groupby("quarter")["p_high_filtered"].mean().rename("hmm_q_p")
    qs = qmean.reset_index()
    qs = qs[qs["quarter"].isin(set(panel["quarter"]))].reset_index(drop=True)
    kq = max(1, int(round(0.30 * len(qs))))
    qs["hmm_q_top30"] = np.where(qs["hmm_q_p"].rank(ascending=False, method="first") <= kq, "high", "low")
    qs.to_csv(OUT / "hmm_quarterly_state.csv", index=False)
    qvol = pd.read_csv(QVOL / "output/state_quarters.csv")
    qq = qs.merge(qvol[["quarter", "full_vol_bp"]], on="quarter", how="left")
    diag["quarterly_hmm"] = {
        "n_quarters": int(len(qs)), "k_high": int(kq),
        "high_quarters": qs.loc[qs["hmm_q_top30"] == "high", "quarter"].tolist(),
        "quarter_corr_with_full_vol": float(qq["hmm_q_p"].corr(qq["full_vol_bp"])),
    }
    (OUT / "hmm_fit_diagnostics.json").write_text(json.dumps(diag, indent=1))

    st = frames["order0"].reset_index()[["date", "p_high_filtered", "p_high_smoothed", "order0_05", "order0_30", "order0_smoothed"]].copy()
    st1 = frames["order1"].reset_index()[["date", "order1_05", "order1_30", "order1_smoothed"]].copy()
    st = st.merge(st1, on="date", how="outer")
    p = panel.merge(st, on="date", how="left", validate="many_to_one")
    p = p.merge(qs[["quarter", "hmm_q_p", "hmm_q_top30"]], on="quarter", how="left")
    p2, risk, rev, acc, dis, con = prep_outcomes(p, daily, cp)
    state_cols = ["order0_05", "order0_30", "order0_smoothed", "order1_05", "hmm_q_top30"]
    dis = dis.merge(p[["date"] + state_cols].drop_duplicates("date"), on="date", how="left", validate="many_to_one")

    state_cols = {
        "HMM order0 filtered p>0.5 (main)": "order0_05",
        "HMM order0 filtered top30%": "order0_30",
        "HMM order0 smoothed p>0.5": "order0_smoothed",
        "HMM order1 filtered p>0.5": "order1_05",
        "HMM order0 quarterly top30%": "hmm_q_top30",
    }
    rows = []
    for label, col in state_cols.items():
        for oc, df, out, note in [
            ("Revision Frequency", risk, "revision_event", "risk set; first reports excluded"),
            ("Revision Size", rev, "abs_size_bp", "revision_event=1; abs(log revision) bp"),
            ("Forecast Disagreement", dis, "disagreement_bp", "date x target cells, >=2 institutions"),
        ]:
            r = qv.binary_diff(df, out, col, note)
            r.update({"outcome": oc, "state_variant": label})
            rows.append(r)
        a = acc.dropna(subset=[col]).copy(); a = a[a[col].isin(["low", "high"])]
        a["high"] = (a[col] == "high").astype(float)
        m = qv.cluster_ols(a["sq_error_bp2"].to_numpy(float), pd.DataFrame({"high": a["high"]}), a["date"])
        rmse = a.groupby(col)["sq_error_bp2"].mean().pow(0.5)
        rh, rl = float(rmse.get("high", np.nan)), float(rmse.get("low", np.nan))
        ms = float(m.bse.get("high", np.nan))
        rows.append({"outcome": "Forecast Accuracy", "state_variant": label,
                     "high": rh, "low": rl, "diff": rh - rl,
                     "se": ms / (2 * np.nanmean([rh, rl])) if np.isfinite(ms) else np.nan,
                     "p": np.nan, "n": int(len(a)),
                     "n_high": int((a[col] == "high").sum()), "n_low": int((a[col] == "low").sum()),
                     "note": "RMSE (bp); diff = RMSE_high - RMSE_low; delta-method SE"})
        rr = slope_state(con, col)
        rr.update({"outcome": "Consensus Alignment", "state_variant": label,
                   "note": "slope of downward revision on g_100bp; high-low interaction"})
        rows.append(rr)
    tab = pd.DataFrame(rows)
    tab.to_csv(OUT / "comparison_table_hmm_long.csv", index=False)

    def f(v, d=1):
        return "" if pd.isna(v) else f"{v:.{d}f}"
    order = ["Revision Frequency", "Revision Size", "Forecast Accuracy", "Forecast Disagreement", "Consensus Alignment"]
    lines = ["# HMM market-return volatility state comparison", "",
             f"Order 0 main: BIC={diag['order0']['bic']:.2f}; high-state sd={diag['order0']['sd'][diag['order0']['high_state']]:.3f}%, "
             f"duration={diag['order0']['expected_durations'][diag['order0']['high_state']]:.2f} days; "
             f"low-state sd={diag['order0']['sd'][1-diag['order0']['high_state']]:.3f}%, "
             f"duration={diag['order0']['expected_durations'][1-diag['order0']['high_state']]:.2f} days.",
             f"Order 1 robustness: BIC={diag['order1']['bic']:.2f}, AR coef={diag['order1']['params'][-1]:.3f}.",
             "", "| Outcome | Variant | high | low | high−low (SE) | N |", "|---|---|---:|---:|---:|---:|"]
    for oc in order:
        sub = tab[tab.outcome == oc]
        for _, r in sub.iterrows():
            if oc == "Revision Frequency":
                mult, nd = 100.0, 2
            elif oc == "Consensus Alignment":
                mult, nd = 1.0, 4
            else:
                mult, nd = 1.0, 1
            lines.append(f"| {oc} | {r['state_variant']} | {f(mult*r['high'], nd)} | {f(mult*r['low'], nd)} | "
                         f"{f(mult*r['diff'], nd)} ({f(mult*r['se'], nd)}) | {int(r['n'])} |")
    lines += ["", "Notes: high/low are HMM high-variance vs low-variance regime. Main uses lagged filtered p>0.5 "
              "(real-time); top30% probability and smoothed are robustness. Order 1 uses a common AR(1) coefficient. "
              "Same outcome definitions as the quarterly-volatility comparison. Descriptive associations only."]
    (BASE / "comparison_table_hmm.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    (OUT / "metadata.json").write_text(json.dumps({
        "panel_rows": int(len(p)), "risk_rows": int(len(risk)), "revisions": int(len(rev)),
        "accuracy_rows": int(len(acc)), "disagreement_cells": int(len(dis)),
        "consensus_rows": int(len(con)), "state_variants": list(state_cols.keys()),
        "order0_bic": diag["order0"]["bic"], "order1_bic": diag["order1"]["bic"],
        "order0_expected_durations": diag["order0"]["expected_durations"],
        "order1_ar_coef": diag["order1"]["params"][-1],
        "quarterly_hmm_high_quarters": diag["quarterly_hmm"]["high_quarters"],
        "quarterly_hmm_corr_full_vol": diag["quarterly_hmm"]["quarter_corr_with_full_vol"],
        "limitations": [
            "HMM parameters are estimated on the full sample; filtered probabilities are real-time given parameters, but a rolling/expanding estimation is a later robustness.",
            "Gaussian emission; fat tails and residual volatility clustering are not fully modelled.",
            "High/low regime labels are assigned ex post by estimated variance.",
            "State is market FX volatility, not policy regime.",
        ],
    }, indent=1))


if __name__ == "__main__":
    main()
