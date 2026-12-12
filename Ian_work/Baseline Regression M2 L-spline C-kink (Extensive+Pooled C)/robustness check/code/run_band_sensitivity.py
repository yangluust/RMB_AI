#!/usr/bin/env python3
"""Band-width sensitivity for the cleaned-direction S3 kink."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parents[2]
OUT = BASE / "robustness check/output"
OUT.mkdir(parents=True, exist_ok=True)
CFG = json.loads((BASE / "robustness check/config/robustness.json").read_text())
KNOTS = json.loads((BASE / "config/knots.json").read_text())

spec = importlib.util.spec_from_file_location("rm", BASE / "code/run_models.py")
rm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rm)

SIGMA_LR_Z = float(KNOTS["sigma_lr_bp"]) / 100.0
TERMS = ["Wplus", "Xplus", "Wminus", "Xminus"] + rm.SPLINE


def set_kink(df: pd.DataFrame, mult: float) -> None:
    c = mult * SIGMA_LR_Z * (df["L"] - 1.0) ** 0.5
    df["Wplus"] = df["Zplus"].clip(upper=c)
    df["Xplus"] = (df["Zplus"] - c).clip(lower=0.0)
    df["Wminus"] = df["Zminus"].clip(upper=c)
    df["Xminus"] = (df["Zminus"] - c).clip(lower=0.0)


def main() -> None:
    df = rm.load()
    rows = []
    for mult in CFG["band_multipliers"]:
        set_kink(df, float(mult))
        outside_neg = int((df["Xminus"] > 0).sum())
        outside_pos = int((df["Xplus"] > 0).sum())
        for oc in CFG["outcomes"]:
            r = rm.fit(df, oc, TERMS)
            neg_within = rm.wald(r, [{"Wminus": 1.0}])
            neg_extra = rm.wald(r, [{"Xminus": 1.0}])
            neg_eq = rm.wald(r, [{"Wminus": 1.0, "Xminus": -1.0}])
            pos_eq = rm.wald(r, [{"Wplus": 1.0, "Xplus": -1.0}])
            rows.append({
                "multiplier": float(mult), "outcome": oc,
                "beta1_neg": r["params"]["Wminus"], "se1_neg": r["bse"]["Wminus"],
                "t1_neg": r["tvalues"]["Wminus"], "p1_neg": neg_within["p"],
                "beta2_neg": r["params"]["Xminus"], "se2_neg": r["bse"]["Xminus"],
                "t2_neg": r["tvalues"]["Xminus"], "p2_neg": neg_extra["p"],
                "eq_p_neg": neg_eq["p"],
                "beta1_pos": r["params"]["Wplus"], "se1_pos": r["bse"]["Wplus"],
                "beta2_pos": r["params"]["Xplus"], "se2_pos": r["bse"]["Xplus"],
                "eq_p_pos": pos_eq["p"],
                "outside_neg_rows": outside_neg, "outside_pos_rows": outside_pos,
                "outside_neg_share": outside_neg / len(df),
                "outside_pos_share": outside_pos / len(df),
                "n": r["n"], "dates": r["dates"],
            })
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "band_sensitivity.csv", index=False)
    print(out[["multiplier", "outcome", "beta2_neg", "p2_neg", "eq_p_neg", "outside_neg_rows"]].to_string(index=False))
    print(f"saved {OUT / 'band_sensitivity.csv'}")


if __name__ == "__main__":
    main()
