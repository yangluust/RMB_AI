#!/usr/bin/env python3
from pathlib import Path
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[2]
OUT = BASE / "robustness check/output"
FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)
cfg = json.loads((BASE / "config/specs.json").read_text())
outcomes = cfg["outcomes"]
colors = {outcomes[0]: "#2c5f8a", outcomes[1]: "#b5651d", outcomes[2]: "#3d7a3d"}
plt.rcParams.update({"font.size": 8.8, "axes.spines.top": False, "axes.spines.right": False})

band = pd.read_csv(OUT / "band_sensitivity.csv")
fig, axes = plt.subplots(1, 2, figsize=(9.8, 3.8), constrained_layout=True)
ax = axes[0]
for oc in outcomes:
    d = band[band.outcome == oc].sort_values("multiplier")
    ax.errorbar(d.multiplier, d.beta2_neg, yerr=1.96 * d.se2_neg, fmt="o-", color=colors[oc],
                ms=4, capsize=2, lw=1.2, label=oc)
ax.axhline(0, color="k", lw=0.7)
ax.axvline(1.96, color="k", ls=":", lw=0.8)
ax.set_xlabel("band multiplier")
ax.set_ylabel("extra beyond-band slope, negative side")
ax.set_title("Band-width sensitivity", fontsize=9)
ax.legend(frameon=False, fontsize=7)
ax2 = axes[1]
for oc in outcomes:
    d = band[band.outcome == oc].sort_values("multiplier")
    ax2.plot(d.multiplier, d.eq_p_neg, "o-", color=colors[oc], ms=4, lw=1.2, label=oc)
ax2.axhline(0.05, color="k", ls=":", lw=0.8)
ax2.axvline(1.96, color="k", ls=":", lw=0.8)
ax2.set_xlabel("band multiplier")
ax2.set_ylabel("p (within slope = extra slope)")
ax2.set_title("Negative-side kink test", fontsize=9)
ax2.legend(frameon=False, fontsize=7)
fig.savefig(FIG / "fig_band_sensitivity.png", dpi=200, bbox_inches="tight")

b = pd.read_csv(OUT / "binned_profile.csv")
bins = ["[0,0.5)", "[0.5,1)", "[1,1.5)", "[1.5,2)", "[2,3)", "[3,inf)"]
pos_rows = int(band[(band.multiplier == 1.96) & (band.outcome == outcomes[0])].outside_pos_rows.iloc[0])
fig, axes = plt.subplots(1, 2, figsize=(10.0, 3.9), constrained_layout=True)
for ax, side, title in [
    (axes[0], "negative", "Model-free profile: negative side"),
    (axes[1], "positive", f"Positive side ({pos_rows} rows beyond the band)"),
]:
    for oc in outcomes:
        d = b[(b.side == side) & (b.outcome == oc)].set_index("bin").reindex(bins)
        x = np.arange(len(bins))
        ax.errorbar(x, d["mean"], yerr=1.96 * d["se_cluster"], fmt="o-", color=colors[oc],
                    ms=4, capsize=2, lw=1.2, label=oc)
    ax.axvline(1.0, color="k", ls=":", lw=0.8)
    ax.set_xticks(range(len(bins)))
    ax.set_xticklabels(bins, rotation=25, ha="right", fontsize=7)
    ax.set_ylabel("revision probability")
    ax.set_title(title, fontsize=9)
    ax.legend(frameon=False, fontsize=7)
fig.savefig(FIG / "fig_binned_profile.png", dpi=200, bbox_inches="tight")
print(f"saved {FIG}")
