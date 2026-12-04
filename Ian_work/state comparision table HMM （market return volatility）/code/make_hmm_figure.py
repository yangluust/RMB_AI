#!/usr/bin/env python3
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "output"
plt.rcParams.update({"font.sans-serif": ["Arial Unicode MS", "Hiragino Sans GB", "Heiti SC"],
                     "axes.unicode_minus": False, "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False})
s = pd.read_csv(OUT / "hmm_state_daily.csv", parse_dates=["date"])
fig, axes = plt.subplots(2, 1, figsize=(10.5, 5.2), sharex=True,
                         gridspec_kw={"height_ratios": [1.5, 1]}, constrained_layout=True)
fe = pd.read_csv("/Users/ianwang/Desktop/lumpy forecast CNY:USD Nov 2026/Fixed Effects: institution, quarter and horizon/output/behavior_fe_panel_h252.csv.gz",
                 usecols=["date", "px_close_1d_log_change"], low_memory=False)
fe["date"] = pd.to_datetime(fe["date"])
ret = fe.drop_duplicates("date").set_index("date")["px_close_1d_log_change"].dropna() * 100
ax = axes[0]
ax.plot(ret.index, ret.values, color="#3b5b7a", lw=0.7)
ax.axhline(0, color="k", lw=0.6)
hi = s["order0_05"] == "high"
for _, row in s.loc[hi].iterrows():
    pass
# merge state dates for shading
hmm = s.set_index("date")
ax.fill_between(hmm.index, ax.get_ylim()[0] if ax.get_ylim()[0] < 0 else -1.5,
                ax.get_ylim()[1] if ax.get_ylim()[1] > 0 else 1.5,
                where=hmm["order0_smoothed"].eq("high"), color="#C44E52", alpha=0.18, lw=0,
                transform=ax.get_xaxis_transform())
ax.set_ylabel("daily return (%)")
ax.set_title("HMM market-return volatility state (2-state, order 0): daily returns, shaded = smoothed high-vol regime", fontsize=9.5)
ax2 = axes[1]
ax2.plot(s.date, s.p_high_filtered, color="#4C72B0", lw=0.9, label="filtered P(high-vol)")
ax2.plot(s.date, s.p_high_smoothed, color="#DD8452", lw=1.1, alpha=0.8, label="smoothed P(high-vol)")
ax2.axhline(0.5, color="k", ls=":", lw=0.8)
ax2.set_ylabel("P(high-vol)")
ax2.set_ylim(0, 1.02)
ax2.legend(frameon=False, fontsize=7, loc="upper left")
ax2.set_title("Filtered (real-time) vs smoothed high-vol probability", fontsize=9)
fig.savefig(OUT / "fig_hmm_state.png", dpi=200, bbox_inches="tight")
print("saved", OUT / "fig_hmm_state.png")
