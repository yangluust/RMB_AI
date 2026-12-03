#!/usr/bin/env python3
"""M2 extensive + intensive models with constant-c cleaned forecasts.

Extensive: raw outcomes with raw prior, raw outcomes with cleaned prior, and
cleaned-direction outcomes with cleaned prior.
Intensive: raw vs cleaned signed/absolute size; cleaned-direction groups use
Du_clean/Dd_clean (the user-requested reclassification).
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
MODULE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code/lib"))
from bridge import absorb, ols_cluster  # noqa: E402

CFG = json.loads((MODULE / "config/cleaned_m2.json").read_text())
OUT = MODULE / "output"
PARENT = MODULE / CFG["output"]
FE = ["company", "decision_quarter", "horizon_bin"]
CLUSTER = ["date"]
LB = ["1-10", "11-15", "16-21", "22-42", "43-63", "64-105", "106-147", "148+"]
LBD = [f"Lbin_{x}" for x in LB[1:]]
CTRL = ["Gplus", "Gminus", "Rplus", "Rminus", "Bplus", "Bminus", "vol_z"]


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def fit(
    df: pd.DataFrame,
    outcome: str,
    prior: str,
    mask: pd.Series,
    label: str,
    include_controls: bool = True,
) -> dict:
    terms = ["Zcumplus", "Zcumminus"] + LBD
    if include_controls:
        terms = terms + CTRL + [prior]
    d = df.loc[mask].dropna(subset=terms + [outcome]).copy()
    if len(d) == 0:
        raise ValueError(label)
    Xa, levels = absorb(d, terms + [outcome], FE)
    X = np.column_stack([np.ones(len(d)), Xa[:, :-1]])
    y = Xa[:, -1]
    r = ols_cluster(y, X, d, FE, CLUSTER, levels)
    fitted = X @ r["beta"]
    ssr = float(np.sum((y - fitted) ** 2))
    sst = float(np.sum(y ** 2))
    names = ["const"] + terms
    return {
        "label": label,
        "outcome": outcome,
        "prior_control": prior if include_controls else "none",
        "include_controls": include_controls,
        "terms": terms,
        "n": int(r["n"]),
        "dates": int(d["date"].nunique()),
        "clusters": int(r["clusters"]),
        "r2_within": 1.0 - ssr / sst if sst > 0 else np.nan,
        "params": {t: float(b) for t, b in zip(names, r["beta"])},
        "bse": {t: float(b) for t, b in zip(names, r["se"])},
        "tvalues": {t: float(b) for t, b in zip(names, r["t"])},
        "pvalues": {t: float(b) for t, b in zip(names, r["p"])},
    }


def main() -> None:
    df = pd.read_csv(PARENT, parse_dates=["date"], low_memory=False)
    for x in LB[1:]:
        df[f"Lbin_{x}"] = df["Lbin"].astype(str).eq(x).astype(int)
    df["Dminus"] = df["Du"] - df["Dd"]
    df["Dminus_clean"] = df["Du_clean"] - df["Dd_clean"]

    base = df["base_sample"].astype(bool)
    clean = base & df["cleaned_available"].astype(bool)
    d1 = clean & df["D"].eq(1)

    models: dict[str, dict] = {}

    # Extensive: raw full sample
    for out in ["D", "Du", "Dd", "Dminus"]:
        models[f"E_raw_full_{out}"] = fit(df, out, "prior_log", base, f"E_raw_full_{out}")

    # Extensive: same cleaned sample; raw vs cleaned prior; cleaned directions
    for out in ["D", "Du", "Dd", "Dminus"]:
        models[f"E_raw_same_{out}"] = fit(df, out, "prior_log", clean, f"E_raw_same_{out}")
        models[f"E_clean_prior_{out}"] = fit(
            df, out, "cleaned_prior_log", clean, f"E_clean_prior_{out}"
        )
    for out in ["D_clean", "Du_clean", "Dd_clean", "Dminus_clean"]:
        models[f"E_clean_dir_{out}"] = fit(
            df, out, "cleaned_prior_log", clean, f"E_clean_dir_{out}"
        )

    # Intensive: raw full sample
    for out, sample, tag in [
        ("Y", df["D"].eq(1) & base, "signed_all"),
        ("absY", df["D"].eq(1) & base, "abs_all"),
        ("absY", df["Du"].eq(1) & base, "abs_up"),
        ("absY", df["Dd"].eq(1) & base, "abs_down"),
    ]:
        models[f"I_raw_full_{tag}"] = fit(df, out, "prior_log", sample, f"I_raw_full_{tag}")

    # Intensive on the same cleaned sample
    models["I_raw_same_signed_all"] = fit(df, "Y", "prior_log", d1, "I_raw_same_signed_all")
    models["I_raw_same_abs_all"] = fit(df, "absY", "prior_log", d1, "I_raw_same_abs_all")
    models["I_raw_same_abs_up"] = fit(
        df, "absY", "prior_log", d1 & df["Du"].eq(1), "I_raw_same_abs_up"
    )
    models["I_raw_same_abs_down"] = fit(
        df, "absY", "prior_log", d1 & df["Dd"].eq(1), "I_raw_same_abs_down"
    )

    # Cleaned outcome; cleaned prior; raw overall D=1
    models["I_clean_signed_all"] = fit(
        df, "cleaned_revision_bp", "cleaned_prior_log", d1, "I_clean_signed_all"
    )
    models["I_clean_abs_all"] = fit(
        df, "abs_cleaned_revision_bp", "cleaned_prior_log", d1, "I_clean_abs_all"
    )

    # Cleaned outcome, cleaned directions (user-requested)
    models["I_clean_abs_clean_up"] = fit(
        df, "abs_cleaned_revision_bp", "cleaned_prior_log", d1 & df["Du_clean"].eq(1),
        "I_clean_abs_clean_up",
    )
    models["I_clean_abs_clean_down"] = fit(
        df, "abs_cleaned_revision_bp", "cleaned_prior_log", d1 & df["Dd_clean"].eq(1),
        "I_clean_abs_clean_down",
    )

    # Raw outcome, cleaned directions (reclassification only)
    models["I_raw_abs_clean_up"] = fit(
        df, "absY", "prior_log", d1 & df["Du_clean"].eq(1), "I_raw_abs_clean_up"
    )
    models["I_raw_abs_clean_down"] = fit(
        df, "absY", "prior_log", d1 & df["Dd_clean"].eq(1), "I_raw_abs_clean_down"
    )

    # Cleaned outcome, raw directions (cleaning only)
    models["I_clean_abs_raw_up"] = fit(
        df, "abs_cleaned_revision_bp", "cleaned_prior_log", d1 & df["Du"].eq(1),
        "I_clean_abs_raw_up",
    )
    models["I_clean_abs_raw_down"] = fit(
        df, "abs_cleaned_revision_bp", "cleaned_prior_log", d1 & df["Dd"].eq(1),
        "I_clean_abs_raw_down",
    )

    rows = []
    for label, m in models.items():
        for t in ["const"] + m["terms"]:
            rows.append(
                {
                    "model": label,
                    "outcome": m["outcome"],
                    "prior_control": m["prior_control"],
                    "term": t,
                    "estimate": m["params"].get(t),
                    "se": m["bse"].get(t),
                    "t": m["tvalues"].get(t),
                    "p": m["pvalues"].get(t),
                    "n": m["n"],
                    "dates": m["dates"],
                    "clusters": m["clusters"],
                }
            )
    pd.DataFrame(rows).to_csv(OUT / "coefficients.csv", index=False)

    scale = 1.0 - float(CFG["c"])
    summary_rows = []
    for label, m in models.items():
        summary_rows.append({
            "model": label, "outcome": m["outcome"], "prior": m["prior_control"],
            "controls": m["include_controls"], "n": m["n"], "dates": m["dates"],
            "clusters": m["clusters"],
            "b_Zplus": m["params"]["Zcumplus"], "t_Zplus": m["tvalues"]["Zcumplus"],
            "b_Zminus": m["params"]["Zcumminus"], "t_Zminus": m["tvalues"]["Zcumminus"],
            "b_Zplus_rescaled": m["params"]["Zcumplus"] * scale if label.startswith("I_clean") else np.nan,
            "b_Zminus_rescaled": m["params"]["Zcumminus"] * scale if label.startswith("I_clean") else np.nan,
            "r2_within": m["r2_within"],
        })
    pd.DataFrame(summary_rows).to_csv(OUT / "summary.csv", index=False)

    coverage = json.loads((OUT / "coverage.json").read_text())
    payload = {
        "spec": {
            "c": CFG["c"],
            "formula": CFG["cleaning"]["formula"],
            "exposure": "cumulative Z+ / Z- with Lbin dummies (M2)",
            "controls": "G+/G-, prior log (raw or cleaned), R+/R-, B+/B-, V",
            "fe": FE,
            "inference": "date-cluster CR1 t(G-1)",
            "sample": "M2 base sample; intensive D=1",
            "directions": "raw D/Du/Dd for raw models; Du_clean/Dd_clean for cleaned-direction models",
        },
        "coverage": coverage,
        "models": models,
        "limitations": [
            "c is fixed at the pooled estimate 0.4221; no first-stage uncertainty.",
            "c is a static level association; same-day report timing is not resolved.",
            "Cleaning mechanically rescales the outcome by 1/(1-c)=1.73; compare rescaled effects.",
            "Cleaned-direction groups exclude cleaned exactly-zero revisions; there are none in this sample.",
            "Conditional associations, not causal effects; no structural private-belief claim.",
        ],
    }
    (OUT / "results.json").write_text(json.dumps(payload, indent=1, allow_nan=False) + "\n")
    meta = {
        "command": "python3.13 code/run_models.py",
        "c": CFG["c"],
        "parent": CFG["output"],
        "parent_sha256": sha(PARENT),
        "code_sha256": sha(Path(__file__)),
        "config_sha256": sha(MODULE / "config/cleaned_m2.json"),
        "randomness": "none",
    }
    (OUT / "run_metadata.json").write_text(json.dumps(meta, indent=1) + "\n")

    for k in [
        "E_raw_full_D", "E_clean_prior_D", "E_clean_dir_D_clean",
        "I_raw_same_abs_all", "I_clean_abs_all",
        "I_clean_abs_clean_up", "I_clean_abs_clean_down",
    ]:
        m = models[k]
        print(
            f"{k:28s} n={m['n']:6d} "
            f"bZ+={m['params']['Zcumplus']: .4f} t={m['tvalues']['Zcumplus']: .2f} "
            f"bZ-={m['params']['Zcumminus']: .4f} t={m['tvalues']['Zcumminus']: .2f}"
        )


if __name__ == "__main__":
    main()
