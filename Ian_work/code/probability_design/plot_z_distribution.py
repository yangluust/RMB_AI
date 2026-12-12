#!/usr/bin/env python3
"""Distribution of signed cumulative net FD Z."""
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
P = ROOT / "(preset)Cumulative Fixing Deviation between two adjustments/Cumulative FD Variants/output/net/cumulative_fd_panel.csv.gz"

df = pd.read_csv(P, usecols=["date","fixing_day_index","previous_forecast_reset_fixing_day_index",
                             "horizon_fixing_days","cumulative_fd_bp"])
df["date"] = pd.to_datetime(df["date"])
df = df[(df.date>="2017-04-07")&(df.date<="2021-12-10")&(df.horizon_fixing_days<=252)]
df["L"] = df.fixing_day_index - df.previous_forecast_reset_fixing_day_index
df = df[df.cumulative_fd_bp.notna() & df.L.notna() & (df.L>=1)].copy()
df["Z"] = df.cumulative_fd_bp/100.0
z = df["Z"]

q = z.quantile([.001,.005,.01,.05,.10,.25,.50,.75,.90,.95,.99,.995,.999]).round(3).to_dict()
stats = {
 "n": int(len(z)), "mean": float(z.mean()), "sd": float(z.std()),
 "skew": float(z.skew()), "kurtosis": float(z.kurt()),
 "min": float(z.min()), "max": float(z.max()),
 "share_negative": float((z<0).mean()), "share_zero": float((z==0).mean()),
 "share_positive": float((z>0).mean()),
 "quantiles": {str(k): float(v) for k,v in q.items()},
}
(OUT/"z_distribution_stats.json").write_text(json.dumps(stats, indent=1))
print(json.dumps(stats, indent=1))

fig, axes = plt.subplots(2, 2, figsize=(12, 8.5))
ax=axes[0,0]
ax.hist(z, bins=np.linspace(-7.8, 1.3, 120), color="#4C72B0", alpha=0.85)
ax.axvline(0, color="black", lw=1, ls=":")
ax.axvline(z.mean(), color="#C44E52", lw=1.5, label=f"mean = {z.mean():.2f}")
ax.axvline(z.median(), color="#DD8452", lw=1.5, ls="--", label=f"median = {z.median():.2f}")
ax.set_xlabel("Cumulative net FD Z (100 log bp)")
ax.set_ylabel("Rows")
ax.set_title("(a) Full distribution")
ax.legend(frameon=False, fontsize=8); ax.grid(alpha=.2)

ax=axes[0,1]
ax.hist(z[(z>=-2.5)&(z<=1.0)], bins=np.linspace(-2.5,1.0,90), color="#4C72B0", alpha=0.85)
ax.axvline(0, color="black", lw=1, ls=":")
ax.axvline(z.mean(), color="#C44E52", lw=1.5)
ax.set_xlabel("Cumulative net FD Z (100 log bp)")
ax.set_ylabel("Rows")
ax.set_title("(b) Zoom: -2.5 to +1.0 (covers most mass)")
ax.grid(alpha=.2)

ax=axes[1,0]
xs=np.sort(z.to_numpy()); ys=np.arange(1,len(xs)+1)/len(xs)
ax.plot(xs, ys, color="#4C72B0", lw=1.5)
ax.axvline(0, color="black", lw=1, ls=":")
ax.set_xlim(-3,1.2); ax.set_xlabel("Z (100 log bp)"); ax.set_ylabel("Cumulative share")
ax.set_title("(c) CDF"); ax.grid(alpha=.2)

ax=axes[1,1]
groups=[(1,10),(10,25),(25,50),(50,100),(100,252)]
data=[df.loc[(df.L>=a)&(df.L<b),"Z"].to_numpy() for a,b in groups]
bp=ax.boxplot(data, tick_labels=[f"{a}-{b}" for a,b in groups], showfliers=False, patch_artist=True,
              medianprops={"color":"black"}, widths=.6)
for p in bp["boxes"]: p.set_facecolor("#4C72B0"); p.set_alpha(.45)
ax.axhline(0,color="black",lw=1,ls=":")
ax.set_xlabel("L group (fixing days)"); ax.set_ylabel("Z (100 log bp)")
ax.set_title("(d) Z by spell-length group"); ax.grid(axis="y",alpha=.2)
fig.suptitle("Distribution of signed cumulative net FD Z (2017-04 to 2021-12, h<=252)", y=.995)
fig.tight_layout(); fig.savefig(OUT/"fig_z_distribution.png", dpi=220); fig.savefig(OUT/"fig_z_distribution.pdf"); plt.close(fig)

# candidate equal-width bin counts over symmetric range, 15 bins
for lo,hi,nb in [(-2.5,0.5,15),(-2.0,0.5,13),(-2.0,0.5,9)]:
    edges=np.linspace(lo,hi,nb+1)
    idx=np.digitize(z,edges)
    rows=[]
    for b in range(nb+2):
        if b==0: mask=z<lo; lab=f"<{lo}"
        elif b==nb+1: mask=z>=hi; lab=f">={hi}"
        else: mask=(z>=edges[b-1])&(z<edges[b]); lab=f"[{edges[b-1]:.2f},{edges[b]:.2f})"
        d=df[mask]
        rows.append({"scheme":f"{nb}bins_{lo}_{hi}","bin":lab,"rows":len(d),
                     "revisions":int(d.get("revision_event", pd.Series(dtype=int)).sum()) if "revision_event" in d else None})
    print(pd.DataFrame(rows).to_string(index=False))
print("done")
