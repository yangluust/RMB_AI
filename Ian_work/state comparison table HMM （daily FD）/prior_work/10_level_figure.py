#!/usr/bin/env python3
"""Figure: persistent level deviation tests (HMM regime + calibrated scan)."""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PROJ = ROOT.parent / "lumpy forecast CNY:USD Nov 2026"
OUT = HERE / "output"
plt.rcParams.update({
    "font.sans-serif": ["Arial Unicode MS", "Hiragino Sans GB", "Heiti SC"],
    "axes.unicode_minus": False,
    "font.size": 8.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
})


def main():
    fd = pd.read_csv(PROJ / "(preset)Cumulative Fixing Deviation between two adjustments/output/daily_fd_primary.csv",
                     parse_dates=["fixing_date"], usecols=["fixing_date", "daily_fd_bp"])
    fd = fd[(fd.fixing_date >= "2017-01-04") & (fd.fixing_date <= "2021-12-31")]
    fd = fd.dropna(subset=["daily_fd_bp"]).sort_values("fixing_date").reset_index(drop=True)
    p = pd.read_csv(OUT / "hmm_raw_k2_switch_mean_var_p.csv", parse_dates=["date"])
    scan = pd.read_csv(OUT / "level_scan.csv")

    fig = plt.figure(figsize=(10.6, 6.2), constrained_layout=True)
    gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 1])
    ax0 = fig.add_subplot(gs[0, :])
    ax1 = fig.add_subplot(gs[1, 0])
    ax2 = fig.add_subplot(gs[1, 1])

    # ---------------- top: daily FD + stress episodes + scan window
    ax0.plot(fd.fixing_date, fd.daily_fd_bp, color="#3b5b7a", lw=0.7)
    ax0.axhline(0, color="k", lw=0.6)
    hi = p[p.p_low > 0.5].reset_index(drop=True)
    if len(hi):
        hi["gap"] = hi.date.diff().dt.days.fillna(0) > 7
        hi["ep"] = hi.gap.cumsum()
        for _, g in hi.groupby("ep"):
            if len(g) >= 8:
                ax0.axvspan(g.date.min(), g.date.max(), color="#C44E52", alpha=0.16, lw=0)
    scan_start, scan_end = pd.Timestamp("2019-07-31"), pd.Timestamp("2019-10-10")
    for x in [scan_start, scan_end]:
        ax0.axvline(x, color="#DD8452", ls="--", lw=1.1)
    ax0.text(scan_start, 27, " 校准 scan 检出区间\n 2019-07-31–2019-10-10\n L=42, p=0.025",
             fontsize=7, color="#8B4513", va="top")
    ax0.set_ylabel("daily FD (bp)")
    ax0.set_ylim(-43, 33)
    ax0.set_title("日度 FD、2-state HMM stress regime（红色阴影：P>0.5 且持续 ≥8 天）与校准 scan 检出区间", fontsize=9.2)

    # ---------------- bottom left: HMM stress probability
    ma = p.p_low.rolling(5, center=True, min_periods=1).mean()
    ax1.fill_between(p.date, 0, p.p_low, color="#C44E52", alpha=0.18, lw=0)
    ax1.plot(p.date, p.p_low, color="#C44E52", lw=0.7, alpha=0.55, label="raw probability")
    ax1.plot(p.date, ma, color="#8B1A1A", lw=1.5, label="5-day MA (for display)")
    ax1.axhline(0.5, color="k", ls=":", lw=0.9)
    ax1.set_ylim(0, 1.02)
    ax1.set_ylabel("P(stress regime)")
    ax1.set_title("2-state HMM：stress regime 概率\nmean +0.37 / −2.83 bp；duration 16.2 / 8.3 天", fontsize=8.8)
    ax1.legend(frameon=False, fontsize=6.5, loc="upper left")

    # ---------------- bottom right: scan max |z| vs L (categorical x)
    Ls = [21, 42, 63, 90, 126, 180, 252]
    x = np.arange(len(Ls))
    colors = {"raw": "#3b5b7a", "std": "#55A868"}
    labels = {"raw": "raw（demeaned）", "std": "volatility-standardised"}
    for series in ["raw", "std"]:
        d = scan[(scan.series == series) & (scan.L.astype(str) != "multi")].copy()
        d["L"] = d["L"].astype(int)
        d = d.set_index("L").loc[Ls]
        ax2.plot(x, d.max_abs, "o-", color=colors[series], ms=4, lw=1.3, label=labels[series])
        ax2.plot(x, d.crit95_abs, "o--", color=colors[series], ms=2.5, lw=0.9, alpha=0.55,
                 label=labels[series] + " 95% crit")
    ax2.set_xticks(x)
    ax2.set_xticklabels([str(L) for L in Ls])
    ax2.set_xlabel("window length L (fixing days)")
    ax2.set_ylabel("max |z|")
    ax2.set_title("校准 mean-shift scan：raw 在 L=42 显著；\n多尺度校正后 p=0.18；标准化后不显著", fontsize=8.6)
    ax2.legend(frameon=False, fontsize=6.1, loc="upper right")
    # annotate L=42 raw
    ax2.annotate("p=0.025", xy=(1, float(scan[(scan.series == "raw") & (scan.L.astype(str) == "42")].max_abs.iloc[0])),
                 xytext=(1.25, 5.55), fontsize=7, color="#8B4513",
                 arrowprops=dict(arrowstyle="->", color="#8B4513", lw=0.8))

    fig.savefig(OUT / "fig_level_deviation.png", dpi=200, bbox_inches="tight")
    print("saved", OUT / "fig_level_deviation.png")


if __name__ == "__main__":
    main()
