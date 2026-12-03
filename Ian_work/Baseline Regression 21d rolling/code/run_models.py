#!/usr/bin/env python3
"""Estimate the seven baseline models on the 21-day rolling parent."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
MODULE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code/lib"))
from bridge import absorb, ols_cluster

FE = ["company", "decision_quarter", "horizon_bin"]
TERMS = ["Zplus", "Zminus", "Gplus", "Gminus", "prior_log",
         "Rplus", "Rminus", "Bplus", "Bminus", "vol_z"]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def fit(df: pd.DataFrame, outcome: str, terms: list[str], cluster: list[str], label: str) -> dict:
    cols = terms + [outcome]
    d = df.dropna(subset=cols).copy()
    Xa, levels = absorb(d, cols, FE)
    X = np.column_stack([np.ones(len(d)), Xa[:, :-1]])
    y = Xa[:, -1]
    res = ols_cluster(y, X, d, FE, cluster, levels)
    fitted = X @ res["beta"]
    ssr = float(np.sum((y - fitted) ** 2))
    sst = float(np.sum(y ** 2))
    return {
        "label": label,
        "outcome": outcome,
        "terms": terms,
        "cluster": cluster,
        "n": int(res["n"]),
        "clusters": int(res["clusters"]),
        "dates": int(d["date"].nunique()),
        "r2_within": 1.0 - ssr / sst if sst > 0 else np.nan,
        "params": {t: float(b) for t, b in zip(["const"] + terms, res["beta"])},
        "bse": {t: float(b) for t, b in zip(["const"] + terms, res["se"])},
        "tvalues": {t: float(b) for t, b in zip(["const"] + terms, res["t"])},
        "pvalues": {t: float(b) for t, b in zip(["const"] + terms, res["p"])},
    }


def main() -> None:
    cfg = json.loads((MODULE / "config/parent.json").read_text())
    parent_path = MODULE / cfg["output"]
    df = pd.read_csv(parent_path, parse_dates=["date"])
    df = df[df["complete_controls"]].copy()
    df["absY"] = df["Y"].abs()
    df["Dminus"] = df["Du"] - df["Dd"]
    df["Zplus_x_V"] = df["Zplus"] * df["vol_z"]
    df["Zminus_x_V"] = df["Zminus"] * df["vol_z"]

    models = {}
    models["D"] = fit(df, "D", TERMS, ["date"], "D")
    models["Du"] = fit(df, "Du", TERMS, ["date"], "Du")
    models["Dd"] = fit(df, "Dd", TERMS, ["date"], "Dd")
    models["Du_minus_Dd_direct"] = fit(df, "Dminus", TERMS, ["date"], "Du_minus_Dd_direct")

    derived = {t: models["Du"]["params"][t] - models["Dd"]["params"][t] for t in ["const"] + TERMS}
    direct = models["Du_minus_Dd_direct"]["params"]
    models["Du_minus_Dd_derived"] = {
        "label": "Du_minus_Dd_derived", "outcome": "Du - Dd", "terms": TERMS,
        "cluster": ["date"], "n": models["Du"]["n"], "clusters": models["Du"]["clusters"],
        "dates": models["Du"]["dates"], "r2_within": np.nan,
        "params": derived, "bse": {}, "tvalues": {}, "pvalues": {},
        "max_abs_diff_vs_direct": float(max(abs(derived[t] - direct[t]) for t in derived)),
    }

    # robustness: two-way cluster
    for k in ["D", "Du", "Dd"]:
        models[f"{k}_twoway"] = fit(df, k, TERMS, ["date", "company"], f"{k}_twoway")

    # robustness: volatility interactions
    terms_int = TERMS + ["Zplus_x_V", "Zminus_x_V"]
    for k in ["D", "Du", "Dd"]:
        models[f"{k}_interactions"] = fit(df, k, terms_int, ["date"], f"{k}_interactions")

    # robustness: linear signed G
    terms_lin = ["Zplus", "Zminus", "G", "prior_log", "Rplus", "Rminus", "Bplus", "Bminus", "vol_z"]
    for k in ["D", "Du", "Dd"]:
        models[f"{k}_linearG"] = fit(df, k, terms_lin, ["date"], f"{k}_linearG")

    # robustness: complete basket windows
    dfb = df[~df["basket_zero_filled"]].copy()
    for k in ["D", "Du", "Dd"]:
        models[f"{k}_complete_basket"] = fit(dfb, k, TERMS, ["date"], f"{k}_complete_basket")

    # size models
    models["signed_size"] = fit(df[df["D"] == 1], "Y", TERMS, ["date"], "signed_size")
    models["abs_size_all"] = fit(df[df["D"] == 1], "absY", TERMS, ["date"], "abs_size_all")
    models["abs_size_up"] = fit(df[df["Du"] == 1], "absY", TERMS, ["date"], "abs_size_up")
    models["abs_size_down"] = fit(df[df["Dd"] == 1], "absY", TERMS, ["date"], "abs_size_down")

    out = MODULE / "output"
    rows = []
    for label, m in models.items():
        for t in ["const"] + m["terms"]:
            rows.append({"model": label, "term": t, "estimate": m["params"].get(t),
                         "se": m["bse"].get(t), "t": m["tvalues"].get(t),
                         "p": m["pvalues"].get(t), "n": m["n"]})
    pd.DataFrame(rows).to_csv(out / "coefficients.csv", index=False)

    payload = {
        "spec": {
            "exposure": "21-day rolling FD, split Z+/Z-",
            "controls": "G+/G-, prior log, R+/R-, B+/B-, V level",
            "fe": FE,
            "inference": "date-cluster CR1 t(G-1); two-way robustness",
            "sample": cfg["sample"],
            "basket_missing_rule": cfg["basket_missing_rule"],
        },
        "sample": {
            "rows": int(len(df)), "dates": int(df["date"].nunique()),
            "revisions": int(df["D"].sum()), "du": int(df["Du"].sum()), "dd": int(df["Dd"].sum()),
            "basket_zero_filled_rows": int(df["basket_zero_filled"].sum()),
        },
        "models": models,
        "limitations": [
            "2017-2021 only; 2016 is not covered.",
            "Basket missing daily changes contribute zero, per old-project rule.",
            "FD is retrospective; conditional associations, not causal effects.",
            "21-day rolling window is a measurement choice; window sensitivity pending.",
        ],
    }
    (out / "results.json").write_text(json.dumps(payload, indent=1))
    meta = {
        "command": "python3.13 code/run_models.py",
        "parent": cfg["output"],
        "parent_sha256": sha256(parent_path),
        "code_sha256": sha256(Path(__file__)),
        "config_sha256": sha256(MODULE / "config/parent.json"),
        "randomness": "none",
    }
    (out / "run_metadata.json").write_text(json.dumps(meta, indent=1))

    for k in ["D", "Du", "Dd", "signed_size", "abs_size_all", "abs_size_up", "abs_size_down"]:
        m = models[k]
        print(f"{k:14s} n={m['n']:6d} dates={m['dates']:4d} "
              f"bZ+={m['params']['Zplus']: .4f} t={m['tvalues']['Zplus']: .2f} "
              f"bZ-={m['params']['Zminus']: .4f} t={m['tvalues']['Zminus']: .2f}")


if __name__ == "__main__":
    main()
