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
plt.rcParams.update({"font.size": 8.8, "axes.spines.top": False, "axes.spines.right": False})

band = pd.read_csv(OUT / "band_sensitivity.csv")
# ---------------- band sensitivity: beta2_neg with CI and equality p
fig, axes = plt.subplots(1, 2, figsize=(9.8, 3.8), constrained_layout=True)
ax = axes[0]
colors = {"Du": "#2c5f8a", "Dd": "#b5651d", "Dminus": "#3d7a3d"}
for oc in ["Du", "Dd", "Dminus"]:
    d = band[band.outcome == oc].sort_values("multiplier")
    ax.errorbar(d.multiplier, d.beta2_neg, yerr=1.96 * d.se2_neg, fmt="o-", color=colors[oc],
                ms=4, capsize=2, lw=1.2, label=oc)
ax.axhline(0, color="k", lw=0.7)
ax.axvline(1.96, color="k", ls=":", lw=0.8)
ax.set_xlabel("band multiplier (× σ_LR√m)")
ax.set_ylabel("β₂⁻ (extra beyond-band slope)")
ax.set_title("Band-width sensitivity: negative-side extra slope", fontsize=9)
ax.legend(frameon=False, fontsize=7)
ax2 = axes[1]
for oc in ["Du", "Dd", "Dminus"]:
    d = band[band.outcome == oc].sort_values("multiplier")
    ax2.plot(d.multiplier, d.eq_p_neg, "o-", color=colors[oc], ms=4, lw=1.2, label=oc)
ax2.axhline(0.05, color="k", ls=":", lw=0.8)
ax2.axvline(1.96, color="k", ls=":", lw=0.8)
ax2.set_xlabel("band multiplier")
ax2.set_ylabel("p (β₁⁻ = β₂⁻)")
ax2.set_title("Equality test across bands", fontsize=9)
ax2.legend(frameon=False, fontsize=7)
fig.savefig(FIG / "fig_band_sensitivity.png", dpi=200, bbox_inches="tight")
print("saved", FIG / "fig_band_sensitivity.png")

# ---------------- binned profile: negative side
b = pd.read_csv(OUT / "binned_profile.csv")
bins = ["[0,0.5)", "[0.5,1)", "[1,1.5)", "[1.5,2)", "[2,3)", "[3,inf)"]
fig, axes = plt.subplots(1, 2, figsize=(10.0, 3.9), constrained_layout=True)
ax = axes[0]
for oc in ["Du", "Dd", "Dminus"]:
    d = b[(b.side == "negative") & (b.outcome == oc)].set_index("bin").reindex(bins)
    x = np.arange(len(bins))
    ax.errorbar(x, d["mean"], yerr=1.96 * d["se_cluster"], fmt="o-", color=colors[oc],
                ms=4, capsize=2, lw=1.2, label=oc)
ax.axvline(1.0, color="k", ls=":", lw=0.8)
ax.set_xticks(range(len(bins)))
ax.set_xticklabels(bins, rotation=25, ha="right", fontsize=7)
ax.set_ylabel("revision rate")
ax.set_title("Model-free profile: negative side", fontsize=9)
ax.legend(frameon=False, fontsize=7)
ax2 = axes[1]
for oc in ["Du", "Dd", "Dminus"]:
    d = b[(b.side == "positive") & (b.outcome == oc)].set_index("bin").reindex(bins)
    x = np.arange(len(bins))
    ax2.errorbar(x, d["mean"], yerr=1.96 * d["se_cluster"], fmt="o-", color=colors[oc],
                 ms=4, capsize=2, lw=1.2, label=oc)
ax2.axvline(1.0, color="k", ls=":", lw=0.8)
ax2.set_xticks(range(len(bins)))
ax2.set_xticklabels(bins, rotation=25, ha="right", fontsize=7)
ax2.set_ylabel("revision rate")
ax2.set_title("Positive side (appendix; 481 rows)", fontsize=9)
fig.savefig(FIG / "fig_binned_profile.png", dpi=200, bbox_inches="tight")
print("saved", FIG / "fig_binned_profile.png")
