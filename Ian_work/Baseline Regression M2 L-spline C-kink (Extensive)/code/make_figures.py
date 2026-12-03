#!/usr/bin/env python3
"""Figures for the S0-S3 L-spline / C-kink results."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

MODULE = Path(__file__).resolve().parents[1]
OUT = MODULE / "output/results"
FIG = MODULE / "output/figures"
FIG.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.size": 8.5, "axes.spines.top": False, "axes.spines.right": False})

coef = pd.read_csv(OUT / "coefficients_all.csv")
run = json.loads((OUT / "run_metadata.json").read_text())
cfg = json.loads((MODULE / "config/knots.json").read_text())
sigma_lr = float(cfg["sigma_lr_bp"]) / 100.0
mult = float(cfg["primary_knot_multiplier"])

# ---------------- coefficient plot: negative side (primary) and positive (appendix)
fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.2), sharey=False,
                         gridspec_kw={"width_ratios": [1.25, 1]}, constrained_layout=True)
for ax, terms, title in [
    (axes[0], ["Wminus", "Xminus"], "Negative side (primary kink test)"),
    (axes[1], ["Wplus", "Xplus"], "Positive side (appendix; 2 episodes)"),
]:
    d = coef[(coef.spec.isin(["S2_kinkC_only", "S3_both"])) & (coef.term.isin(terms))].copy()
    outcomes = ["Du", "Dd", "Dminus"]
    specs = ["S2_kinkC_only", "S3_both"]
    ylabels = []
    y = 0
    for oc in outcomes:
        for t in terms:
            for spec in specs:
                r = d[(d.outcome == oc) & (d.term == t) & (d.spec == spec)]
                if len(r) != 1:
                    continue
                r = r.iloc[0]
                color = "#2c5f8a" if spec == "S2_kinkC_only" else "#b5651d"
                ax.errorbar(r.estimate, y, xerr=1.96 * r.se, fmt="o", color=color,
                            ms=4, capsize=2, lw=1.1)
                ylabels.append(f"{oc} · {t} · {'S2' if spec == 'S2_kinkC_only' else 'S3'}")
                y += 1
        y += 0.8
    ax.axvline(0, color="k", lw=0.7)
    ax.set_yticks(range(len(ylabels)))
    ax.set_yticklabels(ylabels, fontsize=6.8)
    ax.invert_yaxis()
    ax.set_xlabel("coefficient (95% CI)")
    ax.set_title(title, fontsize=9)
axes[0].legend(handles=[
    plt.Line2D([0], [0], marker="o", color="#2c5f8a", lw=0, label="S2: Lbin + kink"),
    plt.Line2D([0], [0], marker="o", color="#b5651d", lw=0, label="S3: spline + kink"),
], frameon=False, fontsize=7, loc="lower right")
fig.savefig(FIG / "fig_kink_coefficients.png", dpi=200, bbox_inches="tight")
print("saved", FIG / "fig_kink_coefficients.png")

# ---------------- negative-side kink curve, S3 Du
r = coef[(coef.spec == "S3_both") & (coef.outcome == "Du")]
b1 = float(r[r.term == "Wminus"].estimate.iloc[0])
b2 = float(r[r.term == "Xminus"].estimate.iloc[0])
fig, ax = plt.subplots(figsize=(6.4, 3.7), constrained_layout=True)
z = np.linspace(0, 3.2, 500)
for L, color in [(10, "#2c5f8a"), (30, "#b5651d"), (100, "#3d7a3d")]:
    c = mult * sigma_lr * np.sqrt(L - 1)
    y = b1 * np.minimum(z, c) + b2 * np.maximum(z - c, 0)
    ax.plot(z, y, color=color, lw=1.6, label=f"L={L} (knot={c:.2f})")
    ax.axvline(c, color=color, ls=":", lw=0.8, alpha=0.6)
ax.axhline(0, color="k", lw=0.6)
ax.set_xlabel("negative cumulative deviation Z⁻ (100 bp)")
ax.set_ylabel("partial effect on P(revision)")
ax.set_title("S3 negative-side kink: Du", fontsize=9.5)
ax.legend(frameon=False, fontsize=7)
fig.savefig(FIG / "fig_kink_curve_negative.png", dpi=200, bbox_inches="tight")
print("saved", FIG / "fig_kink_curve_negative.png")
