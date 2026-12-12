#!/usr/bin/env python3
"""L-spline and C-kink regressors for the raw parent and the cleaned parent.

The band uses the fixing-deviation long-run variance. Cleaned forecasts do not enter it.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from patsy import dmatrix

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import CLEAN, RAW  # noqa: E402

KNOTS = json.loads((RAW / "config" / "knots.json").read_text(encoding="utf-8"))
LBIN = ["1-10", "11-15", "16-21", "22-42", "43-63", "64-105", "106-147", "148+"]
SPLINE_AUDIT = RAW / "config" / "spline_basis_audit.csv"


def lrv_bartlett(x: np.ndarray, bandwidth: int) -> float:
    centered = x - x.mean()
    n = len(centered)
    scale = float(np.dot(centered, centered) / n)
    for lag in range(1, bandwidth + 1):
        weight = 1.0 - lag / (bandwidth + 1.0)
        scale += 2.0 * weight * float(np.dot(centered[:-lag], centered[lag:]) / n)
    return scale


def compute_sigma() -> dict:
    fd = pd.read_csv(RAW / "daily_fd_primary.csv", parse_dates=["fixing_date"], usecols=["fixing_date", "daily_fd_bp"])
    start, end = KNOTS["daily_fd_sample"]
    fd = fd[(fd["fixing_date"] >= start) & (fd["fixing_date"] <= end)].dropna(subset=["daily_fd_bp"])
    values = fd["daily_fd_bp"].to_numpy(float)
    sd = float(values.std(ddof=1))
    lrv = lrv_bartlett(values, int(KNOTS["lrv_bartlett_bandwidth"]))
    sigma = {
        "n": int(len(values)),
        "sd_bp": sd,
        "lrv_multiplier": lrv / sd**2,
        "sigma_lr_bp": float(np.sqrt(lrv)),
    }
    for key, config_key in [("sd_bp", "sigma_daily_bp"), ("lrv_multiplier", "lrv_multiplier"), ("sigma_lr_bp", "sigma_lr_bp")]:
        if not np.isclose(sigma[key], float(KNOTS[config_key]), atol=1e-8, rtol=1e-10):
            raise ValueError(f"{key} is {sigma[key]}, config {KNOTS[config_key]}")
    if sigma["n"] != 1215:
        raise ValueError(f"daily FD count {sigma['n']} != 1215")
    return sigma


def spline_basis(length: np.ndarray, knots: list[float]) -> pd.DataFrame:
    basis = dmatrix(
        "cr(L, knots=knots)",
        {"L": np.asarray(length, float), "knots": knots},
        return_type="dataframe",
    ).drop(columns=["Intercept"])
    basis = basis.iloc[:, :5].copy()
    basis.columns = [f"L_spline_{i + 1}" for i in range(basis.shape[1])]
    return basis.reset_index(drop=True)


def check_spline_audit(knots: list[float]) -> None:
    recorded = pd.read_csv(SPLINE_AUDIT)
    built = spline_basis(recorded["L"].to_numpy(float), knots)
    for column in built.columns:
        if not np.allclose(built[column].to_numpy(float), recorded[column].to_numpy(float), rtol=0, atol=1e-10):
            gap = float(np.max(np.abs(built[column].to_numpy(float) - recorded[column].to_numpy(float))))
            raise ValueError(f"spline audit mismatch on {column}: max abs {gap}")


def build_one(parent_path: Path, output_path: Path, *, require_cleaned: bool, sigma: dict) -> dict:
    columns = ["date", "company", "target_id", "L", "Lbin", "Zcum", "Zcumplus", "Zcumminus", "base_sample", "lbin_ok"]
    if require_cleaned:
        columns.append("cleaned_available")
    parent = pd.read_csv(parent_path, usecols=columns, parse_dates=["date"])
    if parent.duplicated(["date", "company", "target_id"]).any():
        raise ValueError(f"parent key is not unique: {parent_path.name}")
    frame = parent.copy()
    frame["m"] = frame["L"] - 1.0
    sigma_lr = sigma["sigma_lr_bp"] / 100.0
    multiplier = float(KNOTS["primary_knot_multiplier"])
    frame["knot_z"] = multiplier * sigma_lr * np.sqrt(frame["m"])
    for label, value in zip(["150", "200", "258"], KNOTS["knot_sensitivity_multipliers"]):
        frame[f"knot_z_{label}"] = float(value) * sigma_lr * np.sqrt(frame["m"])
    frame["Zplus"] = frame["Zcum"].clip(lower=0.0)
    frame["Zminus"] = (-frame["Zcum"]).clip(lower=0.0)
    frame["Wplus"] = np.minimum(frame["Zplus"], frame["knot_z"])
    frame["Xplus"] = np.maximum(frame["Zplus"] - frame["knot_z"], 0.0)
    frame["Wminus"] = np.minimum(frame["Zminus"], frame["knot_z"])
    frame["Xminus"] = np.maximum(frame["Zminus"] - frame["knot_z"], 0.0)
    for label in LBIN:
        frame[f"Lbin_{label}"] = (frame["Lbin"].astype(str) == label).astype(int)
    knots = list(KNOTS["spline_internal_knots"])
    valid = frame["L"].notna()
    basis = spline_basis(frame.loc[valid, "L"].to_numpy(float), knots)
    basis_full = pd.DataFrame(np.nan, index=frame.index, columns=basis.columns)
    basis_full.loc[valid, :] = basis.to_numpy()
    frame = pd.concat([frame.reset_index(drop=True), basis_full.reset_index(drop=True)], axis=1)
    frame["analysis_sample"] = frame["base_sample"].astype(bool) & frame["lbin_ok"].astype(bool)
    if require_cleaned:
        frame["analysis_sample"] = frame["analysis_sample"] & frame["cleaned_available"].astype(bool)
    analysis = frame[frame["analysis_sample"]]
    needed = ["L", "Zcum", "Zplus", "Zminus", "knot_z", "Wplus", "Xplus", "Wminus", "Xminus"]
    if analysis[needed].isna().any().any():
        raise ValueError("analysis sample contains missing regressor inputs")
    wx_plus = float(np.max(np.abs(analysis["Wplus"] + analysis["Xplus"] - analysis["Zplus"])))
    wx_minus = float(np.max(np.abs(analysis["Wminus"] + analysis["Xminus"] - analysis["Zminus"])))
    knot_error = float(np.max(np.abs(analysis["knot_z"] - multiplier * sigma_lr * np.sqrt(analysis["m"]))))
    if max(wx_plus, wx_minus, knot_error) > 1e-10:
        raise ValueError("kink regressor identity failed")
    spline_cols = [c for c in frame.columns if c.startswith("L_spline_")]
    if not np.isfinite(analysis[spline_cols].to_numpy(float)).all():
        raise ValueError("non-finite spline basis")
    rank = int(np.linalg.matrix_rank(np.column_stack([np.ones(len(analysis)), analysis[spline_cols].to_numpy(float)])))
    if rank != len(spline_cols) + 1:
        raise ValueError(f"spline design rank {rank} != {len(spline_cols) + 1}")
    keep = [
        "date", "company", "target_id", "base_sample", "lbin_ok", "analysis_sample",
        "L", "Lbin", "m", "Zcum", "Zcumplus", "Zcumminus", "Zplus", "Zminus",
        "knot_z", "knot_z_150", "knot_z_200", "knot_z_258",
        "Wplus", "Xplus", "Wminus", "Xminus",
    ]
    if require_cleaned:
        keep.append("cleaned_available")
    keep += [f"Lbin_{label}" for label in LBIN] + spline_cols
    frame[keep].to_csv(output_path, index=False, compression={"method": "gzip", "mtime": 0}, date_format="%Y-%m-%d")
    return {
        "rows": int(len(frame)),
        "analysis_rows": int(len(analysis)),
        "analysis_dates": int(analysis["date"].nunique()),
        "xplus_rows": int((analysis["Xplus"] > 0).sum()),
        "xminus_share": float((analysis["Xminus"] > 0).mean()),
        "output": str(output_path),
    }


def main() -> None:
    knots = list(KNOTS["spline_internal_knots"])
    check_spline_audit(knots)
    sigma = compute_sigma()
    raw = build_one(CLEAN / "parent_diagnostics.csv.gz", CLEAN / "regressors_raw.csv.gz", require_cleaned=False, sigma=sigma)
    cleaned = build_one(CLEAN / "cleaned_m2_parent.csv.gz", CLEAN / "regressors_cleaned.csv.gz", require_cleaned=True, sigma=sigma)
    if raw["analysis_rows"] != 232178 or raw["analysis_dates"] != 1216 or raw["xplus_rows"] != 481:
        raise ValueError(f"raw regressor support mismatch: {raw}")
    if not np.isclose(raw["xminus_share"], 0.0598463248025222, rtol=0, atol=1e-12):
        raise ValueError(f"raw Xminus share {raw['xminus_share']}")
    if cleaned["analysis_rows"] != 231446 or cleaned["analysis_dates"] != 1216:
        raise ValueError(f"cleaned regressor support mismatch: {cleaned}")
    audit = {"sigma": sigma, "raw": raw, "cleaned": cleaned, "spline_audit": "matched"}
    (CLEAN / "regressor_audit.json").write_text(json.dumps(audit, indent=1))
    print(json.dumps(audit, indent=1))


if __name__ == "__main__":
    main()
