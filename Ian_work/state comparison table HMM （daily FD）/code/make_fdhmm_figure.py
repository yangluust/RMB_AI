#!/usr/bin/env python3
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

ROOT = Path("/Users/ianwang/Desktop/lumpy forecast CNY:USD Nov 2026")
BASE = ROOT / "state comparasion table HMM （daily FD）"
OUT = BASE / "output"
plt.rcParams.update({"font.sans-serif": ["Arial Unicode MS", "Hiragino Sans GB", "Heiti SC"],
                     "axes.unicode_minus": False, "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False})
fd = pd.read_csv(ROOT / "(preset)Cumulative Fixing Deviation between two adjustments/output/daily_fd_primary.csv",
                 parse_dates=["fixing_date"], usecols=["fixing_date", "daily_fd_bp"])
fd = fd[(fd.fixing_date >= "2017-01-04") & (fd.fixing_date <= "2021-12-31")].dropna(subset=["daily_fd_bp"]).sort_values("fixing_date")
s = pd.read_csv(OUT / "fd_hmm_state_daily.csv", parse_dates=["date"])
fig, axes = plt.subplots(2, 1, figsize=(10.5, 5.2), sharex=False,
                         gridspec_kw={"height_ratios": [1.5, 1]}, constrained_layout=True)
ax = axes[0]
ax.plot(fd.fixing_date, fd.daily_fd_bp, color="#3b5b7a", lw=0.7)
ax.axhline(0, color="k", lw=0.6)
hmm = s.set_index("date")
ax.fill_between(hmm.index, -50, 55, where=hmm["fd_05"].eq("high"), color="#C44E52", alpha=0.18, lw=0)
ax.set_ylim(-50, 55)
ax.set_ylabel("daily FD (bp)")
ax.set_title("HMM on daily FD: policy-stress regime (2-state, AR(1)); shaded = lagged filtered P(stress)>0.5", fontsize=9.5)
ax2 = axes[1]
ax2.plot(s.date, s.p_stress_filtered, color="#4C72B0", lw=0.9, label="filtered P(stress)")
ax2.plot(s.date, s.p_stress_smoothed, color="#DD8452", lw=1.1, alpha=0.85, label="smoothed P(stress)")
ax2.axhline(0.5, color="k", ls=":", lw=0.8)
ax2.set_ylabel("P(stress)")
ax2.set_ylim(0, 1.02)
ax2.legend(frameon=False, fontsize=7, loc="upper left")
ax2.set_title("Filtered (real-time) vs smoothed stress probability", fontsize=9)
fig.savefig(OUT / "fig_fdhmm_state.png", dpi=200, bbox_inches="tight")
print("saved", OUT / "fig_fdhmm_state.png")
