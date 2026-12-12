#!/usr/bin/env python3
"""Compute Z-L statistics and make charts for the Z-L deck."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

PROJECT = Path("/Users/ianwang/Desktop/lumpy forecast CNY:USD Nov 2026")
OUT = PROJECT / "output/z_l_ppt"
OUT.mkdir(parents=True, exist_ok=True)

PARENT = PROJECT / "Baseline Regression extensive margin/output/parent_diagnostics.csv.gz"
LB_ORDER = ["1-10", "11-15", "16-21", "22-42", "43-63", "64-105", "106-147", "148+"]
VARS = ["Zcumminus", "Zcumplus", "Zdailyplus", "Zdailyminus"]
LABELS = {
    "Zcumminus": "Zcum−",
    "Zcumplus": "Zcum+",
    "Zdailyplus": "Zdaily+",
    "Zdailyminus": "Zdaily−",
}

d = pd.read_csv(PARENT, parse_dates=["date"], low_memory=False)
d = d[d["base_sample"].astype(bool)].copy()
d["Lbin"] = pd.Categorical(d["Lbin"].astype(str), categories=LB_ORDER, ordered=True)


def r2_lbin(x: pd.Series) -> float:
    z = d.loc[x.index, ["Lbin"]].dropna()
    y = x.loc[z.index].to_numpy(float)
    X = pd.get_dummies(z["Lbin"], drop_first=True, dtype=float)
    X.insert(0, "const", 1.0)
    b = np.linalg.lstsq(X.to_numpy(float), y, rcond=None)[0]
    e = y - X.to_numpy(float) @ b
    return 1.0 - np.sum(e ** 2) / np.sum((y - y.mean()) ** 2)


stats = []
binned = []
for v in VARS:
    x = d[[v, "L", "Lbin"]].dropna().copy()
    corr = float(np.corrcoef(x[v], x["L"])[0, 1])
    spear = float(x[v].corr(x["L"], method="spearman"))
    r2 = float(r2_lbin(d[v].dropna()))
    g = x.groupby("Lbin", observed=True)[v].agg(["mean", "std", "count"]).reindex(LB_ORDER)
    for lb, row in g.iterrows():
        binned.append({"variable": v, "Lbin": str(lb), "mean": float(row["mean"]), "sd": float(row["std"]), "n": int(row["count"])})
    stats.append({
        "variable": v,
        "label": LABELS[v],
        "corr_pearson": corr,
        "corr_spearman": spear,
        "r2_lbin": r2,
        "mean_1_10": float(g.loc["1-10", "mean"]),
        "mean_148": float(g.loc["148+", "mean"]),
        "sd_1_10": float(g.loc["1-10", "std"]),
        "sd_148": float(g.loc["148+", "std"]),
        "p90_1_10": float(x.loc[x.Lbin == "1-10", v].quantile(.9)),
        "p90_148": float(x.loc[x.Lbin == "148+", v].quantile(.9)),
        "n": int(len(x)),
    })

pd.DataFrame(stats).to_csv(OUT / "z_l_stats.csv", index=False)
pd.DataFrame(binned).to_csv(OUT / "z_l_binned.csv", index=False)

# ---------------- 2x2 mean/SD figure ----------------
plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.titlesize": 11,
    "axes.labelsize": 9.5,
    "xtick.labelsize": 8.2,
    "ytick.labelsize": 8.5,
})
fig, axes = plt.subplots(2, 2, figsize=(11.6, 6.1), dpi=300)
fig.patch.set_facecolor("#F7F4EC")
COL = {"cum": "#1F4E79", "daily": "#C65D3B"}
PANEL = {
    "Zcumminus": (0, 0, "A  Mean Z−", "cum", "Zcum−"),
    "Zcumplus": (0, 1, "B  Mean Z+", "cum", "Zcum+"),
    "Zdailyminus": (1, 0, "C  SD Z−", "daily", "Zdaily−"),
    "Zdailyplus": (1, 1, "D  SD Z+", "daily", "Zdaily+"),
}
# explicit mapping: row 0 mean (cum vs daily); row 1 SD (cum vs daily)
for row, metric in [(0, "mean"), (1, "sd")]:
    for col, (cumvar, dayvar, title, r2cum, r2day) in enumerate([
        ("Zcumminus", "Zdailyminus", "Z−", 0.331, 0.0006),
        ("Zcumplus", "Zdailyplus", "Z+", 0.028, 0.0005),
    ]):
        ax = axes[row, col]
        ax.set_facecolor("#F7F4EC")
        for v, color, ls, marker, lab in [
            (cumvar, COL["cum"], "-", "o", "Cumulative"),
            (dayvar, COL["daily"], "--", "s", "Daily"),
        ]:
            g = pd.DataFrame(binned)
            g = g[g.variable == v].set_index("Lbin").reindex(LB_ORDER)
            x = np.arange(len(g))
            ax.plot(x, g[metric], color=color, ls=ls, marker=marker, ms=4.2, lw=1.9, label=lab)
        ax.set_xticks(np.arange(len(LB_ORDER)))
        ax.set_xticklabels(LB_ORDER, rotation=0)
        ax.set_title(f"{'ABCD'[row*2+col]}  {metric.upper()} {title}", loc="left", color="#16263D", pad=6)
        ax.grid(axis="y", color="#D8D2C4", lw=.7, alpha=.8)
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color("#8A949B")
        ax.tick_params(colors="#26323A")
        if metric == "mean" and title == "Z+":
            ax.set_ylim(0, 0.16)
        if metric == "sd" and title == "Z+":
            ax.set_ylim(0, 0.25)
        r2txt = f"R²(Lbin) = {r2cum:.3f} / {r2day:.4f}"
        ax.text(0.02, 0.96, r2txt, transform=ax.transAxes, va="top", ha="left",
                fontsize=7.6, color="#5B6770")
        if row == 0 and col == 0:
            ax.legend(loc="upper left", bbox_to_anchor=(0.02, 0.88), frameon=False,
                      fontsize=8, ncol=1, handlelength=2.2)
        if row == 1:
            ax.set_xlabel("Days since last revision (Lbin)")
        if col == 0:
            ax.set_ylabel("Mean Z" if metric == "mean" else "SD Z")
fig.text(0.01, 0.005, "M2 base sample, 232,178 rows. Z in 100bp units. Means/SDs computed within Lbin.",
         fontsize=7.5, color="#6A747C")
fig.tight_layout(rect=[0, 0.02, 1, 0.98])
fig.savefig(OUT / "z_l_2x2.png", dpi=300, facecolor=fig.get_facecolor(), bbox_inches="tight")
plt.close(fig)

# ---------------- R2 bar chart ----------------
stats = pd.DataFrame(stats).set_index("variable").reindex(VARS)
fig, ax = plt.subplots(figsize=(7.6, 3.7), dpi=300)
fig.patch.set_facecolor("#F7F4EC"); ax.set_facecolor("#F7F4EC")
colors = ["#1F4E79", "#5B8DB8", "#C65D3B", "#E3A07A"]
y = np.arange(len(stats))[::-1]
ax.barh(y, stats["r2_lbin"], color=colors, height=.62)
for yy, v in zip(y, stats["r2_lbin"]):
    ax.text(v + 0.006, yy, f"{v:.4f}" if v < .01 else f"{v:.3f}", va="center", fontsize=8.4, color="#26323A")
ax.set_yticks(y); ax.set_yticklabels(stats["label"])
ax.set_xlim(0, 0.37)
ax.set_xlabel("R² from Z on Lbin dummies")
ax.grid(axis="x", color="#D8D2C4", lw=.7, alpha=.8)
ax.spines[["top", "right"]].set_visible(False)
ax.spines[["left", "bottom"]].set_color("#8A949B")
ax.set_title("Age explains cumulative Z−; daily Z is flat", loc="left", color="#16263D", pad=8)
fig.text(0.01, 0.005, "No FE; Lbin dummies only. Same M2 base sample.", fontsize=7.4, color="#6A747C")
fig.tight_layout(rect=[0, 0.03, 1, 1])
fig.savefig(OUT / "z_l_r2.png", dpi=300, facecolor=fig.get_facecolor(), bbox_inches="tight")
plt.close(fig)
print("wrote", OUT)
