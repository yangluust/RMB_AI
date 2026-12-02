#!/usr/bin/env python3
"""Estimate I0-I3: state-dependent intensive-margin size models."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

MODULE = Path(__file__).resolve().parents[1]
ROOT = MODULE.parent
sys.path.insert(0, str(ROOT / "code/lib"))
from bridge import absorb, ols_cluster

CFG = json.loads((MODULE / "config/specs.json").read_text())
SAMPLE = MODULE / "output/intensive_state_sample.csv.gz"
OUT = MODULE / "output/results"
OUT.mkdir(parents=True, exist_ok=True)
OLD = ROOT / "Baseline Regression M2 intensive margin/Signed Revision/output/coefficients.csv"

FE = CFG["fixed_effects"]
CONTROLS = CFG["controls"]
LB = ["1-10", "11-15", "16-21", "22-42", "43-63", "64-105", "106-147", "148+"]
LBD = [f"Lbin_{x}" for x in LB[1:]]

MODELS = {
    "I0_intensive_m2": ["Zcumplus", "Zcumminus"],
    "I1_state_main": ["Zcumplus", "Zcumminus", "state_high"],
    "I2_state_interactions": ["Zcumplus", "Zcumminus", "state_high",
                              "state_x_Zplus", "state_x_Zminus"],
    # positive-side X+ has only 4 revisions; not estimable. Negative side only.
    "I3_kink_extension": ["Wminus", "Xminus", "state_high",
                          "state_x_Wminus", "state_x_Xminus"],
}


def fit(df: pd.DataFrame, outcome: str, exposure: list[str]) -> dict:
    terms = exposure + LBD + CONTROLS
    d = df.dropna(subset=terms + [outcome]).copy()
    Xa, levels = absorb(d, terms + [outcome], FE)
    X = np.column_stack([np.ones(len(d)), Xa[:, :-1]])
    y = Xa[:, -1]
    r = ols_cluster(y, X, d, FE, ["date"], levels)
    yorig = d[outcome].to_numpy(float)
    sst = float(((yorig - yorig.mean()) ** 2).sum())
    ssr = float((r["resid"] ** 2).sum())
    names = ["const"] + terms
    return {
        "n": int(r["n"]), "dates": int(d["date"].nunique()), "clusters": int(r["clusters"]),
        "r2": 1 - ssr / sst if sst > 0 else np.nan,
        "names": names,
        "params": {t: float(b) for t, b in zip(names, r["beta"])},
        "bse": {t: float(b) for t, b in zip(names, r["se"])},
        "tvalues": {t: float(b) for t, b in zip(names, r["t"])},
        "pvalues": {t: float(b) for t, b in zip(names, r["p"])},
        "cov": r["cov"],
    }


def main() -> None:
    df = pd.read_csv(SAMPLE, parse_dates=["date"])
    for lab in LB[1:]:
        df[f"Lbin_{lab}"] = (df["Lbin"].astype(str) == lab).astype(int)
    print(f"n={len(df)} dates={df['date'].nunique()} du={int(df.Du.sum())} dd={int(df.Dd.sum())}")
    print("main state:", df["rt_state2"].value_counts().to_dict())

    all_res = {}
    coeff_rows = []
    for model, exposure in MODELS.items():
        all_res[model] = {}
        outdir = OUT / model
        outdir.mkdir(parents=True, exist_ok=True)
        for outcome in ["Y", "absY"]:
            r = fit(df, outcome, exposure)
            all_res[model][outcome] = {k: v for k, v in r.items() if k != "cov"}
            for t in r["names"]:
                coeff_rows.append({"model": model, "outcome": outcome, "term": t,
                                   "estimate": r["params"][t], "se": r["bse"][t],
                                   "t": r["tvalues"][t], "p": r["pvalues"][t],
                                   "n": r["n"], "dates": r["dates"]})
        (outdir / "results.json").write_text(json.dumps({
            "model": model, "exposure": exposure, "controls": CONTROLS, "fe": FE,
            "cluster": "date", "outcomes": ["Y", "absY"],
            "results": all_res[model],
        }, indent=1))
        print(f"{model}: n={all_res[model]['Y']['n']} dates={all_res[model]['Y']['dates']}")

    pd.DataFrame(coeff_rows).to_csv(OUT / "coefficients_all.csv", index=False)

    # I0 validation against saved intensive M2 main
    old = pd.read_csv(OLD)
    old = old[old["model"] == "main"].set_index("term")["estimate"]
    max_diff = 0.0
    for t, b in all_res["I0_intensive_m2"]["Y"]["params"].items():
        if t in old.index:
            max_diff = max(max_diff, abs(b - float(old.loc[t])))
    validation = {"max_abs_diff": float(max_diff), "tolerance": 1e-8,
                  "passed": bool(max_diff < 1e-8),
                  "n": all_res["I0_intensive_m2"]["Y"]["n"]}
    (OUT / "i0_validation.json").write_text(json.dumps(validation, indent=1))
    print(f"I0 validation: max|diff|={max_diff:.3e} passed={validation['passed']}")
    if not validation["passed"]:
        raise SystemExit("I0 does not reproduce intensive M2; aborting")

    # direction composition: I2 separately for Du=1 / Dd=1 (descriptive)
    dir_rows = []
    for direction, sub in [("Du", df[df.Du == 1]), ("Dd", df[df.Dd == 1])]:
        r = fit(sub, "Y", MODELS["I2_state_interactions"])
        for t in ["Zcumplus", "Zcumminus", "state_high", "state_x_Zplus", "state_x_Zminus"]:
            dir_rows.append({"direction": direction, "term": t,
                             "estimate": r["params"][t], "se": r["bse"][t],
                             "t": r["tvalues"][t], "p": r["pvalues"][t],
                             "n": r["n"], "dates": r["dates"]})
    pd.DataFrame(dir_rows).to_csv(OUT / "direction_composition.csv", index=False)

    # compact state interaction table
    rows = []
    for model in ["I1_state_main", "I2_state_interactions"]:
        for outcome in ["Y", "absY"]:
            r = all_res[model][outcome]
            for t in [x for x in r["names"] if x.startswith("state") or x.startswith("Zcum")]:
                rows.append({"model": model, "outcome": outcome, "term": t,
                             "estimate": r["params"][t], "se": r["bse"][t],
                             "t": r["tvalues"][t], "p": r["pvalues"][t], "n": r["n"]})
    pd.DataFrame(rows).to_csv(OUT / "state_interactions.csv", index=False)

    print("\nI1 state main:")
    for outcome in ["Y", "absY"]:
        r = all_res["I1_state_main"][outcome]
        print(f"  {outcome}: state={r['params']['state_high']:.2f} (t={r['tvalues']['state_high']:.2f})")
    print("\nI2 state x FD:")
    for outcome in ["Y", "absY"]:
        r = all_res["I2_state_interactions"][outcome]
        print(f"  {outcome}: state={r['params']['state_high']:.2f} "
              f"state*Z+={r['params']['state_x_Zplus']:.2f} (t={r['tvalues']['state_x_Zplus']:.2f}) "
              f"state*Z-={r['params']['state_x_Zminus']:.2f} (t={r['tvalues']['state_x_Zminus']:.2f})")
    print("\nI3 kink x state (Y):")
    r = all_res["I3_kink_extension"]["Y"]
    for t in ["Wminus", "Xminus", "state_x_Wminus", "state_x_Xminus"]:
        print(f"  {t}={r['params'][t]:.3f} (t={r['tvalues'][t]:.2f}, p={r['pvalues'][t]:.3f})")
    print(f"\nsaved {OUT}")


if __name__ == "__main__":
    main()
