#!/usr/bin/env python3
"""Chinese versions of the Z-L charts."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.font_manager import FontProperties

BASE = Path("/Users/ianwang/Desktop/lumpy forecast CNY:USD Nov 2026/output/z_l_ppt")
FONT_PATH = "/System/Library/Fonts/Supplemental/Songti.ttc"
font_manager.fontManager.addfont(FONT_PATH)
FONT = FontProperties(fname=FONT_PATH).get_name()
plt.rcParams.update({
    "font.family": FONT,
    "font.size": 9,
    "axes.titlesize": 11,
    "axes.labelsize": 9.5,
    "xtick.labelsize": 8.2,
    "ytick.labelsize": 8.5,
})

LB_ORDER = ["1-10", "11-15", "16-21", "22-42", "43-63", "64-105", "106-147", "148+"]
VARS = ["Zcumminus", "Zcumplus", "Zdailyplus", "Zdailyminus"]
LABELS = {"Zcumminus": "Zcum−", "Zcumplus": "Zcum+", "Zdailyplus": "Zdaily+", "Zdailyminus": "Zdaily−"}
stats = pd.read_csv(BASE / "z_l_stats.csv").set_index("label")
binned = pd.read_csv(BASE / "z_l_binned.csv")

COL = {"cum": "#1F4E79", "daily": "#C65D3B"}

# 2x2 mean/SD
fig, axes = plt.subplots(2, 2, figsize=(11.6, 6.1), dpi=300)
fig.patch.set_facecolor("#F7F4EC")
for row, metric in [(0, "mean"), (1, "sd")]:
    for col, (cumvar, dayvar, title, r2cum, r2day) in enumerate([
        ("Zcumminus", "Zdailyminus", "Z−", 0.331, 0.0006),
        ("Zcumplus", "Zdailyplus", "Z+", 0.028, 0.0005),
    ]):
        ax = axes[row, col]
        ax.set_facecolor("#F7F4EC")
        for v, color, ls, marker, lab in [
            (cumvar, COL["cum"], "-", "o", "累积"),
            (dayvar, COL["daily"], "--", "s", "单日"),
        ]:
            g = binned[binned.variable == v].set_index("Lbin").reindex(LB_ORDER)
            x = np.arange(len(g))
            ax.plot(x, g[metric], color=color, ls=ls, marker=marker, ms=4.2, lw=1.9, label=lab)
        ax.set_xticks(np.arange(len(LB_ORDER)))
        ax.set_xticklabels(LB_ORDER, rotation=0)
        metric_cn = "均值" if metric == "mean" else "标准差"
        ax.set_title(f"{'ABCD'[row*2+col]}  {title} {metric_cn}", loc="left", color="#16263D", pad=6)
        ax.grid(axis="y", color="#D8D2C4", lw=.7, alpha=.8)
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color("#8A949B")
        ax.tick_params(colors="#26323A")
        if metric == "mean" and title == "Z+":
            ax.set_ylim(0, 0.16)
        if metric == "sd" and title == "Z+":
            ax.set_ylim(0, 0.25)
        ax.text(0.02, 0.96, f"R²(Lbin) = {r2cum:.3f} / {r2day:.4f}", transform=ax.transAxes,
                va="top", ha="left", fontsize=7.6, color="#5B6770")
        if row == 0 and col == 0:
            ax.legend(loc="upper left", bbox_to_anchor=(0.02, 0.88), frameon=False,
                      fontsize=8, ncol=1, handlelength=2.2)
        if row == 1:
            ax.set_xlabel("距上次修订天数（Lbin）")
        if col == 0:
            ax.set_ylabel("Z 均值" if metric == "mean" else "Z 标准差")
fig.text(0.01, 0.005, "M2 base sample，232,178 行；Z 单位 100bp；按 Lbin 计算均值/标准差。",
         fontsize=7.5, color="#6A747C")
fig.tight_layout(rect=[0, 0.02, 1, 1])
fig.savefig(BASE / "z_l_cn_2x2.png", dpi=300, facecolor=fig.get_facecolor(), bbox_inches="tight")
plt.close(fig)

# R2 bar
s = stats.reindex(["Zcum−", "Zcum+", "Zdaily−", "Zdaily+"])
fig, ax = plt.subplots(figsize=(7.6, 3.7), dpi=300)
fig.patch.set_facecolor("#F7F4EC"); ax.set_facecolor("#F7F4EC")
colors = ["#1F4E79", "#5B8DB8", "#C65D3B", "#E3A07A"]
y = np.arange(len(s))[::-1]
ax.barh(y, s["r2_lbin"], color=colors, height=.62)
for yy, v in zip(y, s["r2_lbin"]):
    ax.text(v + 0.006, yy, f"{v:.4f}" if v < .01 else f"{v:.3f}", va="center", fontsize=8.4, color="#26323A")
ax.set_yticks(y); ax.set_yticklabels(s.index)
ax.set_xlim(0, 0.37)
ax.set_xlabel("Z 对 Lbin dummies 的 R²")
ax.grid(axis="x", color="#D8D2C4", lw=.7, alpha=.8)
ax.spines[["top", "right"]].set_visible(False)
ax.spines[["left", "bottom"]].set_color("#8A949B")
ax.set_title("预测年龄解释累积 Z−；单日 Z 基本平坦", loc="left", color="#16263D", pad=8)
fig.text(0.01, 0.005, "无 FE；仅 Lbin dummies；同一 M2 base sample。", fontsize=7.4, color="#6A747C")
fig.tight_layout(rect=[0, 0.03, 1, 1])
fig.savefig(BASE / "z_l_cn_r2.png", dpi=300, facecolor=fig.get_facecolor(), bbox_inches="tight")
plt.close(fig)
print("wrote Chinese charts")
