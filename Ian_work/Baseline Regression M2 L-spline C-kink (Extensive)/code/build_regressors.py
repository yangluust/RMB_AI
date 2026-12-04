#!/usr/bin/env python3
"""Build the L-spline and C-kink regressors for the extensive-margin M2 extension.

Reads the existing M2 parent (read-only), computes:
  - m = L - 1
  - the 1.96*sigma_LR*sqrt(m) knot in Z units (100 bp)
  - kink regressors W+, X+, W-, X-
  - natural cubic spline basis in L (fixed internal knots)
  - Lbin dummies
and writes an audited parent plus diagnostic tables.

This script does NOT estimate models and does NOT modify the M2 module.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from patsy import dmatrix

MODULE = Path(__file__).resolve().parents[1]
ROOT = MODULE.parent
PARENT = ROOT / "Baseline Regression extensive margin/output/parent_diagnostics.csv.gz"
DAILY_FD = ROOT / "(preset)Cumulative Fixing Deviation between two adjustments/output/daily_fd_primary.csv"
KNOTS_CFG = json.loads((MODULE / "config/knots.json").read_text())
SPEC_CFG = json.loads((MODULE / "config/specs.json").read_text())
OUT = MODULE / "output/regressors"
OUT.mkdir(parents=True, exist_ok=True)

LBIN = SPEC_CFG["lbin_labels"]
REF = "1-10"
STAGE = "2026-11-22"


def lrv_bartlett(x: np.ndarray, bandwidth: int) -> float:
    xm = x - x.mean()
    n = len(xm)
    s = float(np.dot(xm, xm) / n)
    for j in range(1, bandwidth + 1):
        s += 2.0 * (1.0 - j / (bandwidth + 1.0)) * float(np.dot(xm[:-j], xm[j:]) / n)
    return s


def compute_sigma() -> dict:
    fd = pd.read_csv(DAILY_FD, parse_dates=["fixing_date"], usecols=["fixing_date", "daily_fd_bp"])
    start, end = KNOTS_CFG["daily_fd_sample"]
    fd = fd[(fd["fixing_date"] >= start) & (fd["fixing_date"] <= end)].dropna(subset=["daily_fd_bp"])
    x = fd["daily_fd_bp"].to_numpy(float)
    sd = float(x.std(ddof=1))
    lrv = lrv_bartlett(x, int(KNOTS_CFG["lrv_bartlett_bandwidth"]))
    return {
        "n": int(len(x)),
        "start": str(fd["fixing_date"].min().date()),
        "end": str(fd["fixing_date"].max().date()),
        "mean_bp": float(x.mean()),
        "sd_bp": sd,
        "lrv_bp2": lrv,
        "lrv_multiplier": lrv / sd**2,
        "sigma_lr_bp": float(np.sqrt(lrv)),
    }


def main() -> None:
    parent = pd.read_csv(
        PARENT,
        usecols=["date", "company", "target_id", "L", "Lbin", "Zcum",
                 "Zcumplus", "Zcumminus", "base_sample", "lbin_ok"],
        parse_dates=["date"],
    )
    if parent.duplicated(["date", "company", "target_id"]).any():
        raise ValueError("parent key is not unique")
    sigma = compute_sigma()
    for comp_key, cfg_key in [("sd_bp", "sigma_daily_bp"),
                              ("lrv_multiplier", "lrv_multiplier"),
                              ("sigma_lr_bp", "sigma_lr_bp")]:
        expected = float(KNOTS_CFG[cfg_key])
        if not np.isclose(sigma[comp_key], expected, atol=1e-8, rtol=1e-10):
            raise ValueError(f"daily FD {comp_key} mismatch: computed {sigma[comp_key]}, config {expected}")

    df = parent.copy()
    df["m"] = df["L"] - 1.0
    sigma_lr = sigma["sigma_lr_bp"] / 100.0  # Z units are 100 bp
    mult = float(KNOTS_CFG["primary_knot_multiplier"])
    df["knot_z"] = mult * sigma_lr * np.sqrt(df["m"])
    for lab, mlt in zip(["150", "200", "258"], KNOTS_CFG["knot_sensitivity_multipliers"]):
        df[f"knot_z_{lab}"] = float(mlt) * sigma_lr * np.sqrt(df["m"])

    df["Zplus"] = df["Zcum"].clip(lower=0.0)
    df["Zminus"] = (-df["Zcum"]).clip(lower=0.0)
    df["Wplus"] = np.minimum(df["Zplus"], df["knot_z"])
    df["Xplus"] = np.maximum(df["Zplus"] - df["knot_z"], 0.0)
    df["Wminus"] = np.minimum(df["Zminus"], df["knot_z"])
    df["Xminus"] = np.maximum(df["Zminus"] - df["knot_z"], 0.0)

    # Lbin dummies (reference 1-10)
    for lab in LBIN:
        df[f"Lbin_{lab}"] = (df["Lbin"].astype(str) == lab).astype(int)

    # Natural cubic spline in L, fixed internal knots
    knots = list(KNOTS_CFG["spline_internal_knots"])
    valid_L = df["L"].notna()
    basis = dmatrix("cr(L, knots=knots)", {"L": df.loc[valid_L, "L"].to_numpy(float), "knots": knots},
                    return_type="dataframe").drop(columns=["Intercept"])
    # 6 raw columns; one linear combination is redundant with the intercept.
    # Drop the last column: constant + 5 spline columns is full rank 6.
    basis = basis.iloc[:, :5].copy()
    basis.columns = [f"L_spline_{i + 1}" for i in range(basis.shape[1])]
    basis_full = pd.DataFrame(np.nan, index=df.index, columns=basis.columns)
    basis_full.loc[valid_L, :] = basis.to_numpy()
    df = pd.concat([df.reset_index(drop=True), basis_full], axis=1)

    df["analysis_sample"] = df["base_sample"].astype(bool) & df["lbin_ok"].astype(bool)
    analysis = df[df["analysis_sample"]].copy()
    if analysis[["L", "Zcum", "Zplus", "Zminus", "knot_z", "Wplus", "Xplus", "Wminus", "Xminus"]].isna().any().any():
        raise ValueError("analysis sample contains missing regressor inputs")

    # ---------------- audits
    max_wx_plus = float(np.max(np.abs(analysis["Wplus"] + analysis["Xplus"] - analysis["Zplus"])))
    max_wx_minus = float(np.max(np.abs(analysis["Wminus"] + analysis["Xminus"] - analysis["Zminus"])))
    max_knot_formula = float(np.max(np.abs(
        analysis["knot_z"] - mult * sigma_lr * np.sqrt(analysis["m"]))))
    if max(max_wx_plus, max_wx_minus, max_knot_formula) > 1e-10:
        raise ValueError("kink regressor identity failed")

    spline_cols = [c for c in df.columns if c.startswith("L_spline_")]
    spline_finite = bool(np.isfinite(analysis[spline_cols].to_numpy(float)).all())
    if not spline_finite:
        raise ValueError("non-finite spline basis in analysis sample")
    spline_rank = int(np.linalg.matrix_rank(
        np.column_stack([np.ones(len(analysis)), analysis[spline_cols].to_numpy(float)])))
    if spline_rank != len(spline_cols) + 1:
        raise ValueError(f"spline design not full rank: {spline_rank} vs {len(spline_cols)+1}")
    if analysis[spline_cols].isna().any().any():
        raise ValueError("missing spline basis in analysis sample")

    audit = {
        "stage": STAGE,
        "parent": str(PARENT),
        "parent_rows": int(len(df)),
        "base_sample_rows": int(df["base_sample"].sum()),
        "analysis_rows": int(len(analysis)),
        "analysis_dates": int(analysis["date"].nunique()),
        "analysis_first": str(analysis["date"].min().date()),
        "analysis_last": str(analysis["date"].max().date()),
        "L_min": float(analysis["L"].min()),
        "L_max": float(analysis["L"].max()),
        "m_min": float(analysis["m"].min()),
        "m_max": float(analysis["m"].max()),
        "sigma": sigma,
        "sigma_lr_bp": sigma["sigma_lr_bp"],
        "knot_multiplier": mult,
        "knot_min_z": float(df["knot_z"].min()),
        "knot_max_z": float(df["knot_z"].max()),
        "knot_formula_max_abs_error": max_knot_formula,
        "kink_identity_max_abs_error_plus": max_wx_plus,
        "kink_identity_max_abs_error_minus": max_wx_minus,
        "Xplus_nonzero_share_analysis": float((analysis["Xplus"] > 0).mean()),
        "Xminus_nonzero_share_analysis": float((analysis["Xminus"] > 0).mean()),
        "spline_columns": spline_cols,
        "spline_rank": spline_rank,
        "spline_internal_knots": knots,
        "lbin_counts_analysis": analysis["Lbin"].astype(str).value_counts().to_dict(),
        "base_sample_rule": SPEC_CFG["analysis_sample_rule"],
    }
    (OUT / "regressor_audit.json").write_text(json.dumps(audit, indent=1))

    # Lbin-level kink coverage
    rows = []
    for lab in LBIN:
        d = analysis[analysis["Lbin"].astype(str) == lab]
        rows.append({
            "Lbin": lab, "n": int(len(d)),
            "share_Xplus_gt0": float((d["Xplus"] > 0).mean()) if len(d) else np.nan,
            "share_Xminus_gt0": float((d["Xminus"] > 0).mean()) if len(d) else np.nan,
            "mean_knot_z": float(d["knot_z"].mean()) if len(d) else np.nan,
            "max_knot_z": float(d["knot_z"].max()) if len(d) else np.nan,
        })
    pd.DataFrame(rows).to_csv(OUT / "kink_by_lbin.csv", index=False)

    # representative spline basis table
    rep = sorted(set([1, 2, 5, 10, 15, 21, 30, 42, 63, 70, 90, 105, 126, 147, 150, 180, 252, 365, 500, 827]))
    rep = [v for v in rep if v <= float(df["L"].max())]
    rep_df = pd.DataFrame({"L": rep})
    rb = dmatrix("cr(L, knots=knots)", {"L": np.asarray(rep, float), "knots": knots},
                 return_type="dataframe").drop(columns=["Intercept"]).iloc[:, :5].reset_index(drop=True)
    rb.columns = spline_cols
    rep_df = pd.concat([rep_df, rb], axis=1)
    rep_df.to_csv(OUT / "spline_basis_audit.csv", index=False)

    # save
    keep = ["date", "company", "target_id", "base_sample", "lbin_ok", "analysis_sample",
            "L", "Lbin", "m", "Zcum", "Zcumplus", "Zcumminus", "Zplus", "Zminus",
            "knot_z", "knot_z_150", "knot_z_200", "knot_z_258",
            "Wplus", "Xplus", "Wminus", "Xminus"] + \
           [f"Lbin_{lab}" for lab in LBIN] + spline_cols
    save = df[keep].copy()
    save.to_csv(OUT / "parent_with_regressors.csv.gz", index=False, compression="gzip")

    print(json.dumps({k: audit[k] for k in [
        "analysis_rows", "analysis_dates", "analysis_first", "analysis_last",
        "L_min", "L_max", "knot_min_z", "knot_max_z",
        "sigma_lr_bp", "knot_formula_max_abs_error",
        "kink_identity_max_abs_error_plus", "kink_identity_max_abs_error_minus",
        "Xplus_nonzero_share_analysis", "Xminus_nonzero_share_analysis",
        "spline_rank", "spline_columns"]}, indent=1))
    print(f"saved {OUT / 'parent_with_regressors.csv.gz'}")
    print(f"columns: {len(save.columns)}; rows: {len(save)}")


if __name__ == "__main__":
    main()
