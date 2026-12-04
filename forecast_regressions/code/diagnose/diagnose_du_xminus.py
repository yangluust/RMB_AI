#!/usr/bin/env python3
"""Why Du on Xminus loses its marginal slope after consensus-weight cleaning.

Holds the S3 design fixed and separates three data changes:
the 732-row sample drop, Du versus Du_clean, and prior_log versus cleaned_prior_log.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE / "regress"))
sys.path.insert(0, str(CODE))
from paths import CLEAN  # noqa: E402
from run_s3 import CLEAN_CONTROLS, FE, RAW_CONTROLS, fit  # noqa: E402

OUT = Path(__file__).resolve().parent / "output"
KEYS = ["date", "company", "target_id"]
KINK = ["Wplus", "Xplus", "Wminus", "Xminus"]
SPLINE = [f"L_spline_{i}" for i in range(1, 6)]


def pack(result: dict) -> dict:
    return {
        "n": result["n"],
        "dates": result["dates"],
        "estimate": result["params"]["Xminus"],
        "se": result["bse"]["Xminus"],
        "t": result["tvalues"]["Xminus"],
        "p": result["pvalues"]["Xminus"],
        "Wminus": result["params"]["Wminus"],
        "Wminus_t": result["tvalues"]["Wminus"],
    }


def region_rates(frame: pd.DataFrame, outcome: str) -> dict:
    outside = frame["Xminus"] > 0
    rows = {}
    for label, mask in [("outside", outside), ("inside", ~outside), ("all", pd.Series(True, index=frame.index))]:
        part = frame.loc[mask]
        rows[label] = {
            "rows": int(len(part)),
            "dates": int(part["date"].nunique()),
            "mean_outcome": float(part[outcome].mean()),
            "events": int(part[outcome].sum()),
            "mean_xminus": float(part["Xminus"].mean()),
            "sum_xminus": float(part["Xminus"].sum()),
        }
    return rows


def flip_table(frame: pd.DataFrame) -> dict:
    revisions = frame["D"].eq(1)
    up_down = revisions & frame["Du"].eq(1) & frame["Dd_clean"].eq(1)
    down_up = revisions & frame["Dd"].eq(1) & frame["Du_clean"].eq(1)
    outside = frame["Xminus"] > 0
    def block(mask: pd.Series) -> dict:
        part = frame.loc[mask]
        mass = float(part["Xminus"].clip(lower=0).sum())
        return {
            "rows": int(mask.sum()),
            "dates": int(part["date"].nunique()) if len(part) else 0,
            "outside_rows": int((mask & outside).sum()),
            "xminus_mass": mass,
            "mean_y_bp": float(part["Y"].mean()) if len(part) else np.nan,
            "mean_cleaned_bp": float(part["cleaned_revision_bp"].mean()) if len(part) else np.nan,
            "mean_xminus": float(part["Xminus"].mean()) if len(part) else np.nan,
        }
    total_outside_mass = float(frame.loc[outside, "Xminus"].sum())
    up_down_out = up_down & outside
    down_up_out = down_up & outside
    return {
        "up_to_down": block(up_down),
        "down_to_up": block(down_up),
        "outside_xminus_mass": total_outside_mass,
        "up_to_down_share_of_outside_mass": float(frame.loc[up_down_out, "Xminus"].sum() / total_outside_mass),
        "down_to_up_share_of_outside_mass": float(frame.loc[down_up_out, "Xminus"].sum() / total_outside_mass),
        "net_du_change_outside": int((frame.loc[outside, "Du_clean"] - frame.loc[outside, "Du"]).sum()),
        "net_du_change_inside": int((frame.loc[~outside, "Du_clean"] - frame.loc[~outside, "Du"]).sum()),
    }


def outside_profile(frame: pd.DataFrame) -> dict:
    outside = frame.loc[frame["Xminus"] > 0].copy()
    stay_up = outside["Du"].eq(1) & outside["Du_clean"].eq(1)
    flip_down = outside["Du"].eq(1) & outside["Dd_clean"].eq(1)
    flip_up = outside["Dd"].eq(1) & outside["Du_clean"].eq(1)
    stay_down = outside["Dd"].eq(1) & outside["Dd_clean"].eq(1)
    rows = []
    for label, mask in [
        ("stay_up", stay_up),
        ("up_to_down", flip_down),
        ("down_to_up", flip_up),
        ("stay_down", stay_down),
    ]:
        part = outside.loc[mask]
        rows.append({
            "group": label,
            "rows": int(len(part)),
            "mean_xminus": float(part["Xminus"].mean()) if len(part) else np.nan,
            "sum_xminus": float(part["Xminus"].sum()) if len(part) else np.nan,
            "mean_y_bp": float(part["Y"].mean()) if len(part) else np.nan,
            "mean_abs_y_bp": float(part["Y"].abs().mean()) if len(part) else np.nan,
            "mean_cleaned_bp": float(part["cleaned_revision_bp"].mean()) if len(part) else np.nan,
        })
    return {"groups": rows}


def consensus_levels(frame: pd.DataFrame, c: float = 0.4221) -> pd.DataFrame:
    """Recover reference consensus from b = (f - c F) / (1 - c)."""
    out = frame.copy()
    out["consensus_level"] = (out["raw_report_level"] - (1.0 - c) * out["cleaned_report_level"]) / c
    out["consensus_prior"] = (out["raw_prior_level"] - (1.0 - c) * out["cleaned_prior_level"]) / c
    out["consensus_revision_bp"] = 10000.0 * (np.log(out["consensus_level"]) - np.log(out["consensus_prior"]))
    return out


def consensus_profile(frame: pd.DataFrame) -> dict:
    work = consensus_levels(frame)
    outside = work["Xminus"] > 0
    groups = {
        "outside_stay_up": outside & work["Du"].eq(1) & work["Du_clean"].eq(1),
        "outside_up_to_down": outside & work["Du"].eq(1) & work["Dd_clean"].eq(1),
        "outside_down_to_up": outside & work["Dd"].eq(1) & work["Du_clean"].eq(1),
        "inside_up_to_down": ~outside & work["Du"].eq(1) & work["Dd_clean"].eq(1),
        "inside_down_to_up": ~outside & work["Dd"].eq(1) & work["Du_clean"].eq(1),
    }
    rows = []
    for label, mask in groups.items():
        part = work.loc[mask]
        cons = part["consensus_revision_bp"]
        raw = part["Y"]
        rows.append({
            "group": label,
            "rows": int(len(part)),
            "mean_raw_bp": float(raw.mean()) if len(part) else np.nan,
            "median_raw_bp": float(raw.median()) if len(part) else np.nan,
            "mean_consensus_bp": float(cons.mean()) if len(part) else np.nan,
            "median_consensus_bp": float(cons.median()) if len(part) else np.nan,
            "mean_cleaned_bp": float(part["cleaned_revision_bp"].mean()) if len(part) else np.nan,
            "consensus_opposite_raw": int((np.sign(cons) == -np.sign(raw)).sum()) if len(part) else 0,
            "abs_consensus_exceeds_abs_raw": int((cons.abs() > raw.abs()).sum()) if len(part) else 0,
        })
    return {"groups": rows}


def top_dates(frame: pd.DataFrame, mask: pd.Series, k: int = 5) -> list[dict]:
    part = frame.loc[mask]
    if part.empty:
        return []
    counts = part.groupby("date").size().sort_values(ascending=False).head(k)
    return [{"date": str(pd.Timestamp(day).date()), "rows": int(n)} for day, n in counts.items()]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    parent_cols = (
        KEYS + FE + ["D", "Du", "Dd", "Y", "prior_log", "cleaned_prior_log", "cleaned_available",
                     "Du_clean", "Dd_clean", "direction_changed", "cleaned_revision_bp", "base_sample", "lbin_ok",
                     "raw_report_level", "raw_prior_level", "cleaned_report_level", "cleaned_prior_level"]
        + [c for c in RAW_CONTROLS if c != "prior_log"]
    )
    parent = pd.read_csv(CLEAN / "cleaned_m2_parent.csv.gz", usecols=parent_cols, parse_dates=["date"])
    regressors = pd.read_csv(
        CLEAN / "regressors_raw.csv.gz",
        usecols=KEYS + KINK + SPLINE + ["analysis_sample"],
        parse_dates=["date"],
    )
    frame = parent.merge(regressors, on=KEYS, how="inner", validate="one_to_one")
    raw = frame[frame["analysis_sample"].astype(bool)].copy()
    cleaned = raw[raw["cleaned_available"].astype(bool)].copy()
    dropped = raw[~raw["cleaned_available"].astype(bool)].copy()

    specs = {
        "raw_full_prior": fit(raw, "Du", RAW_CONTROLS),
        "intersection_raw_du_prior": fit(cleaned, "Du", RAW_CONTROLS),
        "intersection_raw_du_cleaned_prior": fit(cleaned, "Du", CLEAN_CONTROLS),
        "intersection_clean_du_prior": fit(cleaned, "Du_clean", RAW_CONTROLS),
        "intersection_clean_du_cleaned_prior": fit(cleaned, "Du_clean", CLEAN_CONTROLS),
    }
    outside = cleaned["Xminus"] > 0
    up_down_out = cleaned["D"].eq(1) & cleaned["Du"].eq(1) & cleaned["Dd_clean"].eq(1) & outside
    summary = {
        "raw_rows": int(len(raw)),
        "cleaned_rows": int(len(cleaned)),
        "dropped_rows": int(len(dropped)),
        "dropped_dates": int(dropped["date"].nunique()),
        "dropped_outside_rows": int((dropped["Xminus"] > 0).sum()),
        "dropped_du": int(dropped["Du"].sum()),
        "dropped_mean_du_outside": float(dropped.loc[dropped["Xminus"] > 0, "Du"].mean()) if (dropped["Xminus"] > 0).any() else np.nan,
        "raw_rates": region_rates(raw, "Du"),
        "intersection_raw_du": region_rates(cleaned, "Du"),
        "intersection_clean_du": region_rates(cleaned, "Du_clean"),
        "flips": flip_table(cleaned),
        "outside_profile": outside_profile(cleaned),
        "consensus_profile": consensus_profile(cleaned),
        "up_to_down_outside_top_dates": top_dates(cleaned, up_down_out),
        "specs": {name: pack(result) for name, result in specs.items()},
    }
    (OUT / "du_xminus_diagnosis.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary["specs"], indent=1))
    print(json.dumps(summary["flips"], indent=1))
    print(json.dumps(summary["outside_profile"], indent=1))
    print(json.dumps({
        "dropped": {k: summary[k] for k in ["dropped_rows", "dropped_dates", "dropped_outside_rows", "dropped_du"]},
        "rates_raw": summary["intersection_raw_du"],
        "rates_clean": summary["intersection_clean_du"],
    }, indent=1))


def consensus_only() -> None:
    parent_cols = KEYS + [
        "D", "Du", "Dd", "Y", "cleaned_available", "Du_clean", "Dd_clean", "cleaned_revision_bp",
        "raw_report_level", "raw_prior_level", "cleaned_report_level", "cleaned_prior_level",
    ]
    parent = pd.read_csv(CLEAN / "cleaned_m2_parent.csv.gz", usecols=parent_cols, parse_dates=["date"])
    regressors = pd.read_csv(
        CLEAN / "regressors_raw.csv.gz",
        usecols=KEYS + ["Xminus", "analysis_sample"],
        parse_dates=["date"],
    )
    frame = parent.merge(regressors, on=KEYS, how="inner", validate="one_to_one")
    cleaned = frame[frame["analysis_sample"].astype(bool) & frame["cleaned_available"].astype(bool)]
    profile = consensus_profile(cleaned)
    path = OUT / "du_xminus_diagnosis.json"
    saved = json.loads(path.read_text()) if path.exists() else {}
    saved["consensus_profile"] = profile
    path.write_text(json.dumps(saved, indent=1))
    print(json.dumps(profile, indent=1))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "consensus":
        consensus_only()
    else:
        main()
