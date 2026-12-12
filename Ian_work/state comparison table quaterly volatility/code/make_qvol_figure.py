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
q = pd.read_csv(OUT / "state_quarters.csv")
q["quarter"] = q["quarter"].astype(str)
x = np.arange(len(q))
colors = ["#C44E52" if s == "high" else "#4C72B0" for s in q["state2"]]
fig, ax = plt.subplots(figsize=(10.5, 3.4), constrained_layout=True)
ax.bar(x, q["full_vol_bp"], color=colors, width=0.75, alpha=0.9)
ax.axhline(float(q.loc[q.state2 == "high", "full_vol_bp"].min()), color="#8B1A1A", ls="--", lw=1.0,
           label="2-state cutoff (top 30%)")
q25, q75 = q["full_vol_bp"].quantile([.25, .75])
ax.axhline(q25, color="0.5", ls=":", lw=0.8, label="3-state q25")
ax.axhline(q75, color="0.5", ls=":", lw=0.8, label="3-state q75")
ax.set_xticks(x)
ax.set_xticklabels(q["quarter"], rotation=60, ha="right", fontsize=7)
ax.set_ylabel("quarterly realised FX volatility (bp)")
ax.set_title("Quarterly FX volatility state, 2016Q1–2021Q4（红色 = 2-state high；top 30% = 7/24 quarters）", fontsize=9.5)
ax.legend(frameon=False, fontsize=7, loc="upper right")
fig.savefig(OUT / "fig_qvol_state.png", dpi=200, bbox_inches="tight")
print("saved", OUT / "fig_qvol_state.png")
