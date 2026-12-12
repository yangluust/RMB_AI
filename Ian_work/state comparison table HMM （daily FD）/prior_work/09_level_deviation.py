#!/usr/bin/env python3
"""Test for persistent level deviations in daily FD.

Methods:
  1. HAC (Newey-West) t-test of the full-sample mean.
  2. Calibrated mean-shift scan: fixed L and multi-scale, block-bootstrap null.
  3. Sup-Wald change-point test for an unknown mean break (+ binary segmentation).
  4. 2-state Markov-switching model: regime-specific mean/variance, AR(1).
Both the raw (demeaned) series and a volatility-standardised series are analysed.
Writes only under ci_analysis/output/.
"""
from __future__ import annotations

import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view
from scipy import stats

warnings.filterwarnings("ignore")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PROJ = ROOT.parent / "lumpy forecast CNY:USD Nov 2026"
OUT = HERE / "output"
OUT.mkdir(parents=True, exist_ok=True)

B = 999
SEED = 20261122
LGRID = [21, 42, 63, 90, 126, 180, 252]
TRIM = 0.15
MIN_SEG = 63


# ---------------------------------------------------------------- data
def load_daily():
    fd = pd.read_csv(
        PROJ / "(preset)Cumulative Fixing Deviation between two adjustments/output/daily_fd_primary.csv",
        parse_dates=["fixing_date"], usecols=["fixing_date", "daily_fd_bp", "fd_origin"],
    )
    fd = fd[(fd["fixing_date"] >= "2017-01-04") & (fd["fixing_date"] <= "2021-12-31")]
    fd = fd.dropna(subset=["daily_fd_bp"]).sort_values("fixing_date").reset_index(drop=True)
    d = fd["daily_fd_bp"].to_numpy(float)
    # causal local volatility: 63-day rolling sd, lagged one day; expanding for early obs
    s = pd.Series(d)
    sd = s.rolling(63, min_periods=20).std().shift(1)
    sd.iloc[:20] = s.iloc[:20].expanding(min_periods=5).std()
    sd = sd.bfill().ffill().to_numpy(float)
    e = (d - d.mean()) / sd
    return fd, d, sd, e


def lrv_bartlett(x: np.ndarray, bw: int = 21) -> float:
    xm = x - x.mean()
    n = len(xm)
    s = float(np.dot(xm, xm) / n)
    for j in range(1, bw + 1):
        s += 2.0 * (1.0 - j / (bw + 1.0)) * float(np.dot(xm[:-j], xm[j:]) / n)
    return s


def nw_tstat(x: np.ndarray, bw: int = 21) -> dict:
    n = len(x)
    mu = float(x.mean())
    lrv = lrv_bartlett(x, bw)
    se = float(np.sqrt(lrv / n))
    t = mu / se if se > 0 else np.nan
    p = float(2 * stats.t.sf(abs(t), n - 1)) if np.isfinite(t) else np.nan
    return {"mean": mu, "nw_se": se, "t": float(t), "p": p, "lrv": lrv}


# ---------------------------------------------------------------- scan
def scan_stats(x: np.ndarray, L: int) -> tuple[np.ndarray, np.ndarray]:
    """Window sums and normalized z (global LRV scaling)."""
    w = sliding_window_view(x, L)
    cum = w.sum(axis=1)
    lrv = lrv_bartlett(x, 21)
    z = cum / np.sqrt(L * lrv)
    return cum, z


def scan_max(x: np.ndarray, Lgrid=LGRID) -> dict:
    out = {}
    for L in Lgrid:
        _, z = scan_stats(x, L)
        out[L] = {"z": z, "max_abs": float(np.max(np.abs(z))),
                  "max_neg": float(np.max(-z)), "max_pos": float(np.max(z))}
    return out


def block_indices(n: int, b: int, rng: np.random.Generator) -> np.ndarray:
    nb = int(np.ceil(n / b))
    starts = rng.integers(0, n, size=nb)
    return np.concatenate([(s + np.arange(b)) % n for s in starts])[:n]


def bootstrap_scan_null(x: np.ndarray, B: int, seed: int, block: int = 21,
                        Lgrid=LGRID) -> dict:
    rng = np.random.default_rng(seed)
    n = len(x)
    maxes = {L: np.empty(B) for L in Lgrid}
    multiscale = np.empty(B)
    for b_i in range(B):
        xb = x[block_indices(n, block, rng)]
        ms = []
        for L in Lgrid:
            _, z = scan_stats(xb, L)
            m = float(np.max(np.abs(z)))
            maxes[L][b_i] = m
            ms.append(m)
        multiscale[b_i] = max(ms)
    return {"maxes": maxes, "multiscale": multiscale}


def pvalue(obs: float, null: np.ndarray) -> float:
    return float((1 + np.sum(null >= obs)) / (len(null) + 1))


# ---------------------------------------------------------------- change point
def sup_wald(x: np.ndarray) -> tuple[float, int]:
    """Sup-Wald for a single unknown mean break (global LRV scaling)."""
    n = len(x)
    cs = np.cumsum(x)
    lrv = lrv_bartlett(x, 21)
    lo = int(np.floor(TRIM * n))
    hi = int(np.ceil((1 - TRIM) * n))
    bs = np.arange(lo, hi + 1)
    mu1 = cs[bs - 1] / bs
    mu2 = (cs[-1] - cs[bs - 1]) / (n - bs)
    stat = (mu1 - mu2) ** 2 / (lrv * (1.0 / bs + 1.0 / (n - bs)))
    k = int(np.argmax(stat))
    return float(stat[k]), int(bs[k])


def bootstrap_sup_wald_null(x: np.ndarray, B: int, seed: int, block: int = 21) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = len(x)
    out = np.empty(B)
    for b_i in range(B):
        xb = x[block_indices(n, block, rng)]
        out[b_i], _ = sup_wald(xb)
    return out


def binary_segmentation(x: np.ndarray, crit: float, min_seg: int = MIN_SEG) -> list[dict]:
    """Recursively split a series at sup-Wald breaks above a fixed critical value."""
    n = len(x)
    segs = [(0, n)]
    breaks = []
    changed = True
    while changed:
        changed = False
        new_segs = []
        for (a, b) in segs:
            m = b - a
            if m < 2 * min_seg:
                new_segs.append((a, b))
                continue
            stat, k = sup_wald(x[a:b])
            if stat > crit:
                # break at k (relative to a)
                breaks.append(a + k)
                new_segs.append((a, a + k))
                new_segs.append((a + k, b))
                changed = True
            else:
                new_segs.append((a, b))
        segs = sorted(new_segs)
    return [{"start": a, "end": b, "mean": float(x[a:b].mean()), "n": b - a} for a, b in segs]


# ---------------------------------------------------------------- HMM
def fit_hmm(d: np.ndarray, k: int, switching_variance: bool, switching_ar: bool = False):
    from statsmodels.tsa.regime_switching.markov_autoregression import MarkovAutoregression
    mod = MarkovAutoregression(d, k_regimes=k, order=1, trend="c",
                               switching_variance=switching_variance,
                               switching_ar=switching_ar)
    res = mod.fit(search_reps=80, maxiter=1000, disp=False)
    names = list(res.model.param_names)
    const_idx = [i for i, nm in enumerate(names) if nm.startswith("const")]
    means = [float(res.params[i]) for i in const_idx]
    return res, names, means


def summarize_hmm(res, names, dates: np.ndarray, means: list[float]) -> dict:
    sp = np.asarray(res.smoothed_marginal_probabilities)
    low = int(np.argmin(means))
    p_low = sp[:, low]
    # episodes with p_low > 0.5
    hi = p_low > 0.5
    episodes = []
    if hi.any():
        idx = np.where(hi)[0]
        start = idx[0]
        prev = idx[0]
        for i in idx[1:]:
            if i - prev > 5:  # gap of >5 fixing days ends an episode
                episodes.append((start, prev))
                start = i
            prev = i
        episodes.append((start, prev))
    ep_rows = []
    for a, b in episodes:
        ep_rows.append({"start": str(dates[a]), "end": str(dates[b]),
                        "n_days": int(b - a + 1),
                        "mean_low_prob": float(p_low[a:b + 1].mean())})
    return {"means": means, "low_regime": low, "p_low": p_low,
            "episodes": ep_rows,
            "durations": [float(x) for x in np.atleast_1d(res.expected_durations)],
            "llf": float(res.llf), "bic": float(res.bic), "aic": float(res.aic),
            "param_names": names, "params": [float(x) for x in res.params]}


def main() -> None:
    fd, d, sd, e = load_daily()
    n = len(d)
    dates = fd["fixing_date"].dt.date.to_numpy()
    print(f"n={n} mean={d.mean():.4f} sd={d.std(ddof=1):.4f}")

    dm = d - d.mean()
    e_dm = e - e.mean()
    result: dict = {"n": n, "start": str(dates[0]), "end": str(dates[-1])}

    # ---------------- 1. global HAC mean test
    result["global_mean_raw"] = nw_tstat(d, 21)
    result["global_mean_std"] = nw_tstat(e, 21)
    mb = pd.DataFrame({"year": fd.fixing_date.dt.year, "d": d}) \
        .groupby("year").d.agg(["mean", "std", "count"]).round(6)
    mb.to_csv(OUT / "level_mean_by_year.csv")
    result["mean_by_year"] = mb.to_dict()

    # ---------------- 2. scan
    scan_out = {}
    for name, x in [("raw", dm), ("std", e_dm)]:
        obs = scan_max(x)
        null = bootstrap_scan_null(x, B, SEED)
        rows = []
        for L in LGRID:
            o = obs[L]
            rows.append({
                "series": name, "L": L,
                "max_abs": o["max_abs"], "max_neg": o["max_neg"], "max_pos": o["max_pos"],
                "p_abs": pvalue(o["max_abs"], null["maxes"][L]),
                "p_neg": pvalue(o["max_neg"], null["maxes"][L]),
                "crit95_abs": float(np.quantile(null["maxes"][L], .95)),
            })
        multi = max(o["max_abs"] for o in obs.values())
        rows.append({"series": name, "L": "multi",
                     "max_abs": multi,
                     "p_abs": pvalue(multi, null["multiscale"]),
                     "crit95_abs": float(np.quantile(null["multiscale"], .95))})
        scan_out[name] = {"obs": obs, "null": null, "rows": rows}
    result["scan_rows"] = [r for name in scan_out for r in scan_out[name]["rows"]]
    pd.DataFrame(result["scan_rows"]).to_csv(OUT / "level_scan.csv", index=False)

    # detected episodes at 95% for fixed L (raw and std)
    episodes = {}
    for name, x in [("raw", dm), ("std", e_dm)]:
        o = scan_out[name]["obs"]
        null = scan_out[name]["null"]
        ep = []
        for L in LGRID:
            crit = float(np.quantile(null["maxes"][L], .95))
            z = o[L]["z"]
            hit = np.where(np.abs(z) > crit)[0]
            if not len(hit):
                continue
            # merge overlapping windows
            groups = []
            start = hit[0]
            prev = hit[0]
            for i in hit[1:]:
                if i <= prev + 1:
                    prev = i
                else:
                    groups.append((start, prev))
                    start = i
                    prev = i
            groups.append((start, prev))
            for a, b in groups:
                end_idx = b + L - 1  # last date of the window ending b
                ep.append({"L": L, "window_start": str(dates[a]),
                           "window_end": str(dates[min(end_idx, n - 1)]),
                           "n_windows": int(b - a + 1),
                           "max_abs_z": float(np.max(np.abs(z[a:b + 1]))),
                           "mean_cum_bp": float(np.mean(o[L]["z"][a:b + 1]))})
        episodes[name] = ep
    result["scan_episodes"] = episodes
    (OUT / "level_scan_episodes.json").write_text(json.dumps(episodes, indent=1))

    # ---------------- 3. change points
    cp_out = {}
    for name, x in [("raw", dm), ("std", e_dm)]:
        stat, b = sup_wald(x)
        null = bootstrap_sup_wald_null(x, B, SEED)
        p = pvalue(stat, null)
        crit = float(np.quantile(null, .95))
        segs = binary_segmentation(x, crit)
        cp_out[name] = {
            "sup_wald": stat, "p": p, "crit95": crit,
            "break_index": int(b), "break_date": str(dates[b]),
            "segments": [{"start": str(dates[s["start"]]), "end": str(dates[s["end"] - 1]),
                          "n": s["n"], "mean": s["mean"]} for s in segs],
        }
    result["change_points"] = cp_out
    (OUT / "level_change_points.json").write_text(json.dumps(cp_out, indent=1))

    # ---------------- 4. HMM
    hmm = {}
    # null AR(1) on raw
    from statsmodels.tsa.arima.model import ARIMA
    ar_raw = ARIMA(d, order=(1, 0, 0)).fit()
    ar_std = ARIMA(e, order=(1, 0, 0)).fit()
    hmm["ar1_raw"] = {"llf": float(ar_raw.llf), "bic": float(ar_raw.bic), "aic": float(ar_raw.aic)}
    hmm["ar1_std"] = {"llf": float(ar_std.llf), "bic": float(ar_std.bic), "aic": float(ar_std.aic)}
    for label, series, k, swv in [
        ("raw_k2_switch_mean_var", d, 2, True),
        ("raw_k3_switch_mean_var", d, 3, True),
        ("std_k2_switch_mean_constvar", e, 2, False),
        ("std_k2_switch_mean_var", e, 2, True),
    ]:
        try:
            res, names, means = fit_hmm(series, k, swv, switching_ar=False)
            s = summarize_hmm(res, names, dates[1:], means)
            s["series"] = label
            s["k"] = k
            s["switching_variance"] = swv
            hmm[label] = s
            # save smoothed probability
            pd.DataFrame({"date": dates[1:], "p_low": s["p_low"]}).to_csv(
                OUT / f"hmm_{label}_p.csv", index=False)
        except Exception as ex:
            hmm[label] = {"error": f"{type(ex).__name__}: {ex}"}
    result["hmm"] = {k: v for k, v in hmm.items()}
    hmm_json = {}
    for k, v in hmm.items():
        if "error" in v:
            hmm_json[k] = v
        else:
            hmm_json[k] = {kk: vv for kk, vv in v.items() if kk != "p_low"}
    (OUT / "level_hmm.json").write_text(json.dumps(hmm_json, indent=1))

    # ---------------- print
    print("\n=== global HAC mean test ===")
    print("raw:", {k: round(v, 4) if isinstance(v, float) else v for k, v in result["global_mean_raw"].items()})
    print("std:", {k: round(v, 4) if isinstance(v, float) else v for k, v in result["global_mean_std"].items()})
    print("\n=== scan ===")
    print(pd.DataFrame(result["scan_rows"]).round(3).to_string(index=False))
    print("\n=== scan episodes (95%) ===")
    print(json.dumps(episodes, indent=1)[:3000])
    print("\n=== change points ===")
    print(json.dumps(cp_out, indent=1))
    print("\n=== HMM ===")
    for k, v in hmm.items():
        if "error" in v or "means" not in v:
            print(k, v)
        else:
            print(k, "llf", round(v["llf"], 1), "bic", round(v["bic"], 1),
                  "means", [round(m, 2) for m in v["means"]],
                  "durations", [round(x, 1) for x in v["durations"]],
                  "n_episodes", len(v["episodes"]))

    result_json = {k: v for k, v in result.items() if k not in ("hmm", "mean_by_year")}
    result_json["hmm"] = hmm_json
    # annual means saved separately in level_mean_by_year.csv
    (OUT / "level_deviation_results.json").write_text(json.dumps(result_json, indent=1, default=str))


if __name__ == "__main__":
    main()
