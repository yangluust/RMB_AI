#!/usr/bin/env python3
"""Plot spell length L against cumulative net FD Z+ and Z-."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "output/probability_design"
OUT.mkdir(parents=True, exist_ok=True)
PANEL = ROOT / "(preset)Cumulative Fixing Deviation between two adjustments/Cumulative FD Variants/output/net/cumulative_fd_panel.csv.gz"

df = pd.read_csv(PANEL, usecols=["date", "company", "target_id", "fixing_day_index",
                                 "previous_forecast_reset_fixing_day_index",
                                 "horizon_fixing_days", "cumulative_fd_bp"])
df["date"] = pd.to_datetime(df["date"])
df = df[(df["date"] >= "2017-04-07") & (df["date"] <= "2021-12-10")]
df = df[df["horizon_fixing_days"] <= 252]
df["L"] = df["fixing_day_index"] - df["previous_forecast_reset_fixing_day_index"]
df = df[df["cumulative_fd_bp"].notna() & df["L"].notna() & (df["L"] >= 1)].copy()
df["Z"] = df["cumulative_fd_bp"] / 100.0
df["Zp"] = df["Z"].clip(lower=0)
df["Zm"] = (-df["Z"]).clip(lower=0)

# bin stats
bins = [1, 5, 10, 15, 20, 25, 30, 40, 50, 60, 80, 100, 120, 160, 200, 252, np.inf]
df["Lbin"] = pd.cut(df["L"], bins, right=False)
stats = df.groupby("Lbin", observed=True).agg(
    n=("L", "size"), L_mean=("L", "mean"), L_min=("L", "min"), L_max=("L", "max"),
    Zp_mean=("Zp", "mean"), Zp_sd=("Zp", "std"), Zp_median=("Zp", "median"),
    Zm_mean=("Zm", "mean"), Zm_sd=("Zm", "std"), Zm_median=("Zm", "median"),
).reset_index()
stats["Lbin"] = stats["Lbin"].astype(str)
stats["Zp_se"] = stats["Zp_sd"] / np.sqrt(stats["n"])
stats["Zm_se"] = stats["Zm_sd"] / np.sqrt(stats["n"])
stats.to_csv(OUT / "l_z_bin_stats.csv", index=False)

# R2 on L-bin fixed effects
for c in ["Zp", "Zm"]:
    fit = df.groupby("Lbin", observed=True)[c].transform("mean")
    r2 = 1 - ((df[c] - fit) ** 2).sum() / ((df[c] - df[c].mean()) ** 2).sum()
    print(c, "R2 on L-bin FE", round(float(r2), 4))
print("corr Zp L", round(float(np.corrcoef(df.Zp, df.L)[0, 1]), 3),
      "corr Zm L", round(float(np.corrcoef(df.Zm, df.L)[0, 1]), 3))
print("rows", len(df), "L median", df.L.median(), "L mean", round(df.L.mean(), 1))

fig, axes = plt.subplots(2, 2, figsize=(12, 8.5))
ax = axes[0, 0]
ax.hist(df["L"].clip(upper=252), bins=np.arange(1, 253, 7), color="#4C72B0", alpha=0.85)
ax.axvline(df["L"].median(), color="#C44E52", lw=1.5, label=f"median = {df['L'].median():.0f}")
ax.axvline(df["L"].mean(), color="#DD8452", lw=1.5, ls="--", label=f"mean = {df['L'].mean():.1f}")
ax.set_xlabel("Spell length L (fixing days since last revision)")
ax.set_ylabel("Rows")
ax.set_title("(a) Distribution of L")
ax.legend(frameon=False, fontsize=8)
ax.grid(alpha=0.2)

ax = axes[0, 1]
x = np.arange(len(stats))
ax.errorbar(x - 0.15, stats["Zp_mean"], yerr=1.96 * stats["Zp_se"], fmt="o", ms=3,
            color="#4C72B0", lw=1, capsize=2, label="Z+ mean (95% CI)")
ax.errorbar(x + 0.15, stats["Zm_mean"], yerr=1.96 * stats["Zm_se"], fmt="s", ms=3,
            color="#C44E52", lw=1, capsize=2, label="Z- mean (95% CI)")
ax.set_xticks(x)
ax.set_xticklabels(stats["Lbin"], rotation=45, ha="right", fontsize=7)
ax.set_xlabel("L bin (fixing days)")
ax.set_ylabel("Mean cumulative FD (100 log bp)")
ax.set_title("(b) Mean Z+ and Z- by L")
ax.legend(frameon=False, fontsize=8)
ax.grid(alpha=0.2)

groups = [(1, 5), (5, 10), (10, 20), (20, 40), (40, 80), (80, 160), (160, 252)]
labels = [f"{a}-{b}" for a, b in groups]
def group_data(col):
    out = []
    for a, b in groups:
        s = df.loc[(df.L >= a) & (df.L < b), col]
        out.append(s.to_numpy())
    return out

for ax, col, title, color in [(axes[1, 0], "Zp", "(c) Z+ distribution by L group", "#4C72B0"),
                              (axes[1, 1], "Zm", "(d) Z- distribution by L group", "#C44E52")]:
    data = group_data(col)
    bp = ax.boxplot(data, tick_labels=labels, showfliers=False, patch_artist=True,
                    medianprops={"color": "black"}, widths=0.6)
    for patch in bp["boxes"]:
        patch.set_facecolor(color); patch.set_alpha(0.45)
    ax.set_xlabel("L group (fixing days)")
    ax.set_ylabel("Cumulative FD (100 log bp)")
    ax.set_title(title)
    ax.tick_params(axis="x", labelsize=7, rotation=0)
    ax.grid(axis="y", alpha=0.2)

fig.suptitle("Spell length L vs cumulative net FD (2017-04 to 2021-12, h<=252)", y=0.995)
fig.tight_layout()
fig.savefig(OUT / "fig_l_vs_z.png", dpi=220)
fig.savefig(OUT / "fig_l_vs_z.pdf")
plt.close(fig)

# hexbin density
fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
for ax, col, title, color in [(axes[0], "Zp", "(a) L vs Z+", "#4C72B0"),
                              (axes[1], "Zm", "(b) L vs Z-", "#C44E52")]:
    hb = ax.hexbin(df["L"].clip(upper=252), df[col], gridsize=45, bins="log",
                   cmap="Blues" if col == "Zp" else "Reds", mincnt=1)
    xm = stats["L_mean"]; ym = stats[col + "_mean"]
    ax.plot(xm, ym, color="black", lw=1.8, label="binned mean")
    ax.set_xlabel("L (fixing days, capped at 252)")
    ax.set_ylabel("Cumulative FD (100 log bp)")
    ax.set_title(title)
    ax.legend(frameon=False, fontsize=8)
    fig.colorbar(hb, ax=ax, label="log10(count)")
fig.suptitle("Joint distribution of L and cumulative FD", y=1.0)
fig.tight_layout()
fig.savefig(OUT / "fig_l_vs_z_hexbin.png", dpi=220)
fig.savefig(OUT / "fig_l_vs_z_hexbin.pdf")
plt.close(fig)
print("figures written")
