#!/usr/bin/env python3
"""Diagnostics for the professor's random-walk 95% band proposal.

Read-only on the Nov-2026 project; adapted to write only under diagnostics/output.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.diagnostic import acorr_ljungbox, het_arch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PROJ = HERE.parents[2]
OUT = HERE.parent / "output"
OUT.mkdir(parents=True, exist_ok=True)

LBIN = ["1-10", "11-15", "16-21", "22-42", "43-63", "64-105", "106-147", "148+"]


def lrv_bartlett(x: np.ndarray, bandwidth: int) -> float:
    """Long-run variance with Bartlett kernel, bandwidth = max lag."""
    x = x - x.mean()
    n = len(x)
    g0 = float(np.dot(x, x) / n)
    s = g0
    for j in range(1, bandwidth + 1):
        gj = float(np.dot(x[:-j], x[j:]) / n)
        s += 2.0 * (1.0 - j / (bandwidth + 1.0)) * gj
    return s


def main() -> None:
    # ---------- daily FD series ----------
    fd = pd.read_csv(
        PROJ / "(preset)Cumulative Fixing Deviation between two adjustments/output/daily_fd_primary.csv",
        parse_dates=["fixing_date"],
        usecols=["fixing_date", "daily_fd_bp", "regime", "fd_origin", "is_interpolated"],
    )
    fd = fd[(fd["fixing_date"] >= "2017-01-04") & (fd["fixing_date"] <= "2021-12-31")]
    fd = fd.dropna(subset=["daily_fd_bp"]).sort_values("fixing_date").reset_index(drop=True)
    x = fd["daily_fd_bp"].to_numpy(float)
    n = len(x)
    mean, sd = float(x.mean()), float(x.std(ddof=1))
    mad = float(np.median(np.abs(x - np.median(x))) * 1.4826)
    skew, kurt = float(stats.skew(x)), float(stats.kurtosis(x))
    jb = stats.jarque_bera(x)

    acf = []
    for lag in range(1, 31):
        acf.append(float(np.corrcoef(x[:-lag], x[lag:])[0, 1]))
    lb = acorr_ljungbox(x, lags=[1, 5, 10, 20, 40])
    lb_sq = acorr_ljungbox(x**2, lags=[10, 20])
    arch_lm = het_arch(x, nlags=10)
    signs = np.sign(x)
    signs = signs[signs != 0]
    n_runs = 1 + int(np.sum(signs[1:] != signs[:-1]))
    n_pos = int(np.sum(signs > 0))
    n_neg = int(signs.size - n_pos)
    mu_runs = 2.0 * n_pos * n_neg / signs.size + 1.0
    var_runs = 2.0 * n_pos * n_neg * (2.0 * n_pos * n_neg - signs.size) / (signs.size**2 * (signs.size - 1.0))
    z_runs = (n_runs - mu_runs) / np.sqrt(var_runs)
    p_runs = 2.0 * stats.norm.sf(abs(z_runs))
    half = n // 2
    ks = stats.ks_2samp(x[:half], x[half:])
    lrv = {b: lrv_bartlett(x, b) for b in [0, 1, 3, 5, 10, 21, 42, 63]}

    vr = {}
    for q in [5, 10, 15, 21, 42, 63, 105, 147, 255]:
        if q >= n:
            continue
        sums = np.convolve(x, np.ones(q), mode="valid")  # n-q+1 overlapping windows
        vr[q] = {
            "sum_sd": float(sums.std(ddof=1)),
            "iid_sum_sd": float(sd * np.sqrt(q)),
            "ratio_var": float(sums.var(ddof=1) / (q * sd**2)),
            "ratio_sd": float(sums.std(ddof=1) / (sd * np.sqrt(q))),
        }

    drift_t = mean / (np.sqrt(lrv[21] / n))
    naive_t = mean / (sd / np.sqrt(n))
    daily = {
        "n": n, "start": str(fd.fixing_date.min().date()), "end": str(fd.fixing_date.max().date()),
        "mean_bp": mean, "sd_bp": sd, "mad_bp": mad, "skew": skew, "excess_kurtosis": kurt,
        "jarque_bera": {"stat": float(jb.statistic), "p": float(jb.pvalue)},
        "acf_1_30": acf,
        "ljung_box": {str(int(k)): {"stat": float(v["lb_stat"]), "p": float(v["lb_pvalue"])}
                      for k, v in lb.iterrows()},
        "lrv_bp2": lrv,
        "lrv_multiplier": {b: lrv[b] / (sd**2) for b in lrv},
        "variance_ratio": vr,
        "mean_over_nw_se_t": float(drift_t),
        "mean_naive_t": float(naive_t),
        "ljung_box_squared": {str(int(k)): {"stat": float(v["lb_stat"]), "p": float(v["lb_pvalue"])}
                              for k, v in lb_sq.iterrows()},
        "arch_lm": {"lags": 10, "stat": float(arch_lm[0]), "p": float(arch_lm[1]),
                    "f_stat": float(arch_lm[2]), "f_p": float(arch_lm[3])},
        "runs_test": {"runs": int(n_runs), "z": float(z_runs), "p": float(p_runs)},
        "ks_first_second_half": {"stat": float(ks.statistic), "p": float(ks.pvalue)},
        "mean_by_regime": fd.groupby("regime")["daily_fd_bp"].agg(["count", "mean", "std"]).to_dict(orient="index"),
        "mean_by_year": fd.assign(y=fd.fixing_date.dt.year).groupby("y")["daily_fd_bp"]
        .agg(["count", "mean", "std"]).to_dict(orient="index"),
        "origin_share": fd["fd_origin"].value_counts(normalize=True).to_dict(),
    }

    # ---------- row-level cumulative distribution ----------
    p = pd.read_csv(
        PROJ / "Baseline Regression extensive margin/output/parent_diagnostics.csv.gz",
        parse_dates=["date"],
        usecols=["date", "company", "target_id", "L", "Lbin", "Zcum", "D", "Du", "Dd",
                 "Zcumplus", "Zcumminus", "vol_z", "base_sample"],
    )
    p = p[p["base_sample"]].copy()
    p["Lbin"] = p["Lbin"].astype(str)
    p["m"] = p["L"] - 1.0  # number of daily residuals summed

    # bands in Zcum units (Zcum is in 100 bp)
    s = sd / 100.0
    s_lrv = np.sqrt(lrv[21]) / 100.0
    mu = mean / 100.0
    z_crit = 1.959963984540054
    p["band_iid"] = z_crit * s * np.sqrt(p["m"])
    p["band_drift"] = z_crit * s * np.sqrt(p["m"])
    p["center_drift"] = mu * p["m"]
    p["band_lrv"] = z_crit * s_lrv * np.sqrt(p["m"])
    p["band_driftlrv"] = z_crit * s_lrv * np.sqrt(p["m"])

    p["out_iid"] = p["Zcum"].abs() > p["band_iid"]
    p["out_drift"] = (p["Zcum"] - p["center_drift"]).abs() > p["band_drift"]
    p["out_lrv"] = p["Zcum"].abs() > p["band_lrv"]
    p["out_driftlrv"] = (p["Zcum"] - p["center_drift"]).abs() > p["band_driftlrv"]
    p["z_iid"] = p["Zcum"] / (s * np.sqrt(p["m"]))
    p["z_drift"] = (p["Zcum"] - p["center_drift"]) / (s * np.sqrt(p["m"]))
    p["z_lrv"] = p["Zcum"] / (s_lrv * np.sqrt(p["m"]))

    # excess = signed amount beyond the band
    def excess(z, band, center=0.0):
        return np.sign(z - center) * np.maximum(np.abs(z - center) - band, 0.0)

    p["E_iid"] = excess(p["Zcum"], p["band_iid"])
    p["E_drift"] = excess(p["Zcum"] - p["center_drift"], p["band_drift"])
    p["E_lrv"] = excess(p["Zcum"], p["band_lrv"])

    # ---------- by Lbin table ----------
    rows = []
    for b in LBIN:
        d = p[p["Lbin"] == b]
        if d.empty:
            continue
        iid_sd_theory = float(s * np.sqrt(d["m"]).mean())
        rows.append({
            "Lbin": b, "n": int(len(d)), "L_mean": float(d["L"].mean()),
            "m_mean": float(d["m"].mean()),
            "Z_mean": float(d["Zcum"].mean()), "Z_sd": float(d["Zcum"].std(ddof=1)),
            "Z_q025": float(d["Zcum"].quantile(.025)), "Z_q975": float(d["Zcum"].quantile(.975)),
            "iid_sd_theory": iid_sd_theory,
            "sd_ratio": float(d["Zcum"].std(ddof=1) / iid_sd_theory),
            "out_iid_share": float(d["out_iid"].mean()),
            "out_drift_share": float(d["out_drift"].mean()),
            "out_lrv_share": float(d["out_lrv"].mean()),
            "out_driftlrv_share": float(d["out_driftlrv"].mean()),
            "revisions": int(d["D"].sum()),
            "P_D": float(d["D"].mean()),
            "P_D_out_iid": float(d.loc[d["out_iid"], "D"].mean()),
            "P_D_in_iid": float(d.loc[~d["out_iid"], "D"].mean()),
            "P_D_out_lrv": float(d.loc[d["out_lrv"], "D"].mean()),
            "P_D_in_lrv": float(d.loc[~d["out_lrv"], "D"].mean()),
            "mean_Z_updates": float(d.loc[d["D"] == 1, "Zcum"].mean()),
            "mean_Z_no_update": float(d.loc[d["D"] == 0, "Zcum"].mean()),
            "share_updates_in_iid_band": float((~d.loc[d["D"] == 1, "out_iid"]).mean()),
            "share_updates_in_lrv_band": float((~d.loc[d["D"] == 1, "out_lrv"]).mean()),
        })
    by_lbin = pd.DataFrame(rows)
    by_lbin.to_csv(OUT / "by_lbin.csv", index=False)

    # ---------- overall row-level summary ----------
    overall = {
        "rows": int(len(p)), "dates": int(p["date"].nunique()),
        "L_median": float(p["L"].median()), "L_p95": float(p["L"].quantile(.95)), "L_max": float(p["L"].max()),
        "Z_mean": float(p["Zcum"].mean()), "Z_sd": float(p["Zcum"].std(ddof=1)),
        "out_iid_share": float(p["out_iid"].mean()),
        "out_drift_share": float(p["out_drift"].mean()),
        "out_lrv_share": float(p["out_lrv"].mean()),
        "out_driftlrv_share": float(p["out_driftlrv"].mean()),
        "revision_share": float(p["D"].mean()),
        "revisions": int(p["D"].sum()),
        "P_D_out_iid": float(p.loc[p["out_iid"], "D"].mean()),
        "P_D_in_iid": float(p.loc[~p["out_iid"], "D"].mean()),
        "P_D_out_lrv": float(p.loc[p["out_lrv"], "D"].mean()),
        "P_D_in_lrv": float(p.loc[~p["out_lrv"], "D"].mean()),
        "updates": int(p["D"].sum()),
        "updates_in_iid_band": int(((p["D"] == 1) & ~p["out_iid"]).sum()),
        "updates_out_iid_band": int(((p["D"] == 1) & p["out_iid"]).sum()),
        "share_updates_in_iid_band": float((~p.loc[p["D"] == 1, "out_iid"]).mean()),
        "updates_in_lrv_band": int(((p["D"] == 1) & ~p["out_lrv"]).sum()),
        "share_updates_in_lrv_band": float((~p.loc[p["D"] == 1, "out_lrv"]).mean()),
        "E_iid_nonzero_share": float((p["E_iid"] > 0).mean()),
        "E_lrv_nonzero_share": float((p["E_lrv"] > 0).mean()),
        "corr_E_iid_L": float(np.corrcoef(p["E_iid"], p["L"])[0, 1]),
        "corr_E_iid_Z": float(np.corrcoef(p["E_iid"], p["Zcum"])[0, 1]),
        "corr_E_iid_absZ": float(np.corrcoef(p["E_iid"], p["Zcum"].abs())[0, 1]),
        "corr_Z_L": float(np.corrcoef(p["Zcum"], p["L"])[0, 1]),
        "z_iid": {q: float(p["z_iid"].quantile(q)) for q in [.01, .025, .05, .25, .5, .75, .95, .975, .99]},
        "z_iid_sd": float(p["z_iid"].std(ddof=1)),
        "z_iid_excess_kurt": float(p["z_iid"].kurtosis()),
        "z_drift": {q: float(p["z_drift"].quantile(q)) for q in [.01, .025, .05, .5, .95, .975, .99]},
        "z_drift_sd": float(p["z_drift"].std(ddof=1)),
        "z_lrv": {q: float(p["z_lrv"].quantile(q)) for q in [.01, .025, .05, .5, .95, .975, .99]},
        "z_lrv_sd": float(p["z_lrv"].std(ddof=1)),
        "E_iid": {q: float(p["E_iid"].quantile(q)) for q in [.5, .9, .95, .99]},
        "E_lrv": {q: float(p["E_lrv"].quantile(q)) for q in [.5, .9, .95, .99]},
        "revision_share_by_sign": {
            "Z>0": float(p.loc[p["Zcum"] > 0, "D"].mean()),
            "Z<0": float(p.loc[p["Zcum"] < 0, "D"].mean()),
        },
    }

    # distribution of z_iid by Lbin (test of standard-normal adequacy)
    z_by_bin = p.groupby("Lbin").agg(
        n=("Zcum", "size"), z_mean=("z_iid", "mean"), z_sd=("z_iid", "std"),
        z_kurt=("z_iid", lambda v: v.kurtosis()),
        z_q025=("z_iid", lambda v: v.quantile(.025)), z_q975=("z_iid", lambda v: v.quantile(.975)),
    ).reindex(LBIN).reset_index()
    z_by_bin.to_csv(OUT / "z_by_lbin.csv", index=False)

    out = {"daily": daily, "rows": overall,
           "by_lbin": by_lbin.to_dict(orient="records"),
           "z_by_lbin": z_by_bin.to_dict(orient="records")}
    (OUT / "diagnostics.json").write_text(json.dumps(out, indent=1))

    # console summary
    print("=== daily FD (2017-2021) ===")
    print(f"n={n} mean={mean:.4f} sd={sd:.4f} MAD={mad:.4f} skew={skew:.2f} ex-kurt={kurt:.2f}")
    print("ACF 1-10:", [round(a, 3) for a in acf[:10]])
    print("LRV multiplier by Bartlett bandwidth:",
          {b: round(lrv[b] / sd**2, 3) for b in lrv})
    print("variance-ratio sd:", {q: round(v["ratio_sd"], 3) for q, v in vr.items()})
    print(f"drift mean={mean:.4f} bp/day, naive t={naive_t:.2f}, NW t={drift_t:.2f}")
    print(f"iid extras: LB-sq(10) p={lb_sq.loc[10, 'lb_pvalue']:.3g}; ARCH-LM p={arch_lm[1]:.3g}; "
          f"runs p={p_runs:.3g}; first-vs-second-half KS p={ks.pvalue:.3g}")
    print("\n=== row-level ===")
    for k in ["rows", "out_iid_share", "out_drift_share", "out_lrv_share",
              "P_D_out_iid", "P_D_in_iid", "P_D_out_lrv", "P_D_in_lrv",
              "share_updates_in_iid_band", "share_updates_in_lrv_band",
              "z_iid_sd", "z_iid_excess_kurt", "corr_Z_L", "corr_E_iid_L"]:
        print(f"{k}: {overall[k]}")
    print("\nz_iid quantiles:", {q: round(v, 3) for q, v in overall["z_iid"].items()})
    print("\nby Lbin:")
    print(by_lbin[["Lbin", "n", "L_mean", "Z_mean", "Z_sd", "iid_sd_theory", "sd_ratio",
                   "out_iid_share", "out_lrv_share", "revisions",
                   "share_updates_in_iid_band", "share_updates_in_lrv_band"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
