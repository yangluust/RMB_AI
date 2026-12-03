#!/usr/bin/env python3
from pathlib import Path
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "output/results/S4_l_invariance"
FIG = BASE / "output/figures"
FIG.mkdir(parents=True, exist_ok=True)
cfg = json.loads((BASE / "config/specs.json").read_text())
outcomes = cfg["outcomes"]
colors = {outcomes[0]: "#2c5f8a", outcomes[1]: "#b5651d", outcomes[2]: "#3d7a3d"}
plt.rcParams.update({"font.size": 8.8, "axes.spines.top": False, "axes.spines.right": False})
d = pd.read_csv(OUT / "group_estimates.csv")
groups = ["1-15", "16-42", "43-105", "106+"]
fig, axes = plt.subplots(1, 2, figsize=(9.8, 3.8), constrained_layout=True)
for ax, col, se, title in [(axes[0], "beta1", "se1", "Within-band slope"),
                           (axes[1], "beta2", "se2", "Extra beyond-band slope")]:
    x = np.arange(len(groups))
    for oc in outcomes:
        sub = d[d.outcome == oc].set_index("group").reindex(groups)
        ax.errorbar(x, sub[col], yerr=1.96 * sub[se], fmt="o-", color=colors[oc],
                    ms=4, capsize=2, lw=1.2, label=oc)
    ax.axhline(0, color="k", lw=0.7)
    ax.set_xticks(x)
    ax.set_xticklabels(groups)
    ax.set_xlabel("duration group (fixing days)")
    ax.set_title(title, fontsize=9)
    ax.legend(frameon=False, fontsize=7)
fig.savefig(FIG / "fig_s4_group_slopes.png", dpi=200, bbox_inches="tight")
print("saved", FIG / "fig_s4_group_slopes.png")
