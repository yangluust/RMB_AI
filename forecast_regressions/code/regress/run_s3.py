#!/usr/bin/env python3
"""Estimate S3 for the raw extensive sample and the cleaned-direction sample."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bridge import absorb, ols_cluster  # noqa: E402
from paths import CLEAN, RESULT  # noqa: E402

FE = ["company", "decision_quarter", "horizon_bin"]
RAW_CONTROLS = ["Gplus", "Gminus", "prior_log", "Rplus", "Rminus", "Bplus", "Bminus", "vol_z"]
CLEAN_CONTROLS = ["Gplus", "Gminus", "cleaned_prior_log", "Rplus", "Rminus", "Bplus", "Bminus", "vol_z"]
SPLINE = [f"L_spline_{i}" for i in range(1, 6)]
KINK = ["Wplus", "Xplus", "Wminus", "Xminus"]
EXPOSURE = KINK + SPLINE


def fit(frame: pd.DataFrame, outcome: str, controls: list[str]) -> dict:
    terms = EXPOSURE + controls
    sample = frame.dropna(subset=terms + [outcome]).copy()
    absorbed, levels = absorb(sample, terms + [outcome], FE)
    design = np.column_stack([np.ones(len(sample)), absorbed[:, :-1]])
    outcome_values = absorbed[:, -1]
    estimated = ols_cluster(outcome_values, design, sample, FE, ["date"], levels)
    names = ["const"] + terms
    return {
        "n": int(estimated["n"]),
        "dates": int(sample["date"].nunique()),
        "clusters": int(estimated["clusters"]),
        "names": names,
        "params": {name: float(value) for name, value in zip(names, estimated["beta"])},
        "bse": {name: float(value) for name, value in zip(names, estimated["se"])},
        "tvalues": {name: float(value) for name, value in zip(names, estimated["t"])},
        "pvalues": {name: float(value) for name, value in zip(names, estimated["p"])},
        "cov": estimated["cov"],
    }


def wald(result: dict, restriction: dict[str, float]) -> dict:
    names = result["names"]
    index = {name: i for i, name in enumerate(names)}
    contrast = np.zeros(len(names))
    for term, weight in restriction.items():
        contrast[index[term]] = weight
    beta = np.array([result["params"][name] for name in names])
    variance = float(contrast @ result["cov"] @ contrast)
    difference = float(contrast @ beta)
    stat = difference**2 / variance if variance > 0 else np.nan
    pvalue = float(stats.chi2.sf(stat, 1)) if np.isfinite(stat) else np.nan
    return {"stat": stat, "df": 1, "p": pvalue}


def load_raw() -> pd.DataFrame:
    parent = pd.read_csv(
        CLEAN / "parent_diagnostics.csv.gz",
        usecols=["date", "company", "target_id", "decision_quarter", "horizon_bin", "Du", "Dd"] + RAW_CONTROLS,
        parse_dates=["date"],
    )
    regressors = pd.read_csv(CLEAN / "regressors_raw.csv.gz", parse_dates=["date"])
    frame = parent.merge(regressors, on=["date", "company", "target_id"], how="left", validate="one_to_one")
    if frame["analysis_sample"].isna().any():
        raise ValueError("raw regressor merge lost rows")
    frame = frame[frame["analysis_sample"].astype(bool)].copy()
    frame["Dminus"] = frame["Du"] - frame["Dd"]
    return frame.reset_index(drop=True)


def load_cleaned() -> pd.DataFrame:
    columns = [
        "date", "company", "target_id", "decision_quarter", "horizon_bin",
        "D", "Du", "Dd", "Du_clean", "Dd_clean", "direction_changed", "cleaned_available",
    ] + CLEAN_CONTROLS
    parent = pd.read_csv(CLEAN / "cleaned_m2_parent.csv.gz", usecols=columns, parse_dates=["date"])
    regressors = pd.read_csv(CLEAN / "regressors_cleaned.csv.gz", parse_dates=["date"])
    frame = parent.merge(regressors, on=["date", "company", "target_id"], how="inner", validate="one_to_one")
    if len(frame) != len(parent):
        raise ValueError("cleaned regressor merge changed the parent row count")
    frame = frame[frame["analysis_sample"].astype(bool)].copy()
    frame["Dminus_clean"] = frame["Du_clean"] - frame["Dd_clean"]
    inactive = frame["D"].eq(0)
    if not np.allclose(frame.loc[inactive, ["Du_clean", "Dd_clean"]].to_numpy(float), 0.0):
        raise ValueError("inaction row has a cleaned direction")
    return frame.reset_index(drop=True)


def estimate(frame: pd.DataFrame, outcomes: list[str], controls: list[str]) -> dict:
    fitted = {outcome: fit(frame, outcome, controls) for outcome in outcomes}
    tests = {}
    rows = []
    for outcome, result in fitted.items():
        tests[outcome] = {
            "within_zero": wald(result, {"Wminus": 1.0}),
            "extra_zero": wald(result, {"Xminus": 1.0}),
            "no_kink": wald(result, {"Wminus": 1.0, "Xminus": -1.0}),
        }
        for term in ["Wminus", "Xminus"]:
            rows.append({
                "outcome": outcome,
                "term": term,
                "estimate": result["params"][term],
                "se": result["bse"][term],
                "t": result["tvalues"][term],
                "p": result["pvalues"][term],
                "n": result["n"],
                "dates": result["dates"],
            })
    payload = {
        "n": int(len(frame)),
        "dates": int(frame["date"].nunique()),
        "results": {
            outcome: {key: value for key, value in result.items() if key != "cov"}
            for outcome, result in fitted.items()
        },
        "kink_tests": tests,
        "coefficients": rows,
    }
    return payload


def main() -> None:
    RESULT.mkdir(parents=True, exist_ok=True)
    raw = estimate(load_raw(), ["Du", "Dd", "Dminus"], RAW_CONTROLS)
    cleaned = estimate(load_cleaned(), ["Du_clean", "Dd_clean", "Dminus_clean"], CLEAN_CONTROLS)
    (RESULT / "s3_raw.json").write_text(json.dumps(raw, indent=1))
    (RESULT / "s3_cleaned.json").write_text(json.dumps(cleaned, indent=1))
    print(json.dumps({
        "raw_n": raw["n"],
        "raw_dates": raw["dates"],
        "cleaned_n": cleaned["n"],
        "cleaned_dates": cleaned["dates"],
        "raw_Du_Xminus": raw["results"]["Du"]["params"]["Xminus"],
        "cleaned_Du_Xminus": cleaned["results"]["Du_clean"]["params"]["Xminus"],
    }, indent=1))


if __name__ == "__main__":
    main()
