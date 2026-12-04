#!/usr/bin/env python3
"""Estimate the intensive-state ladder and the I0 replication check.

I0_intensive_m2 keeps vol_z and must match Signed Revision main. The state
ladder (baseline, I1, I2, I3) shares one control list and excludes vol_z.
See config/specs.json and REGRESSION_SPECIFICATION.md.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime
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
SPEC_PATH = MODULE / "config/specs.json"

FE = CFG["fixed_effects"]
CONTROLS = CFG["controls"]
REPLICATION_CONTROLS = CFG["replication_controls"]
LB = ["1-10", "11-15", "16-21", "22-42", "43-63", "64-105", "106-147", "148+"]
LBD = [f"Lbin_{x}" for x in LB[1:]]
LADDER_NAMES = [
    "I0_state_baseline",
    "I1_state_main",
    "I2_state_interactions",
    "I3_kink_extension",
]
LADDER = {name: CFG["models"][name] for name in LADDER_NAMES}
REPLICATION_NAME = CFG["replication_model"]
REPLICATION_EXPOSURE = CFG["models"][REPLICATION_NAME]
OUTCOMES = ["Y", "absY"]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def check_config() -> None:
    if "vol_z" in CONTROLS:
        raise SystemExit("state-ladder controls must not include vol_z")
    if REPLICATION_CONTROLS != CONTROLS + ["vol_z"]:
        raise SystemExit("replication_controls must be the state-ladder controls plus vol_z")
    if REPLICATION_NAME != "I0_intensive_m2":
        raise SystemExit("replication model must stay I0_intensive_m2")
    if REPLICATION_EXPOSURE != ["Zcumplus", "Zcumminus"]:
        raise SystemExit("replication exposure must stay Zcumplus, Zcumminus")


def fit(df: pd.DataFrame, outcome: str, exposure: list[str], controls=None) -> dict:
    use_controls = CONTROLS if controls is None else list(controls)
    terms = list(exposure) + LBD + use_controls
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
        "controls": use_controls,
        "params": {t: float(b) for t, b in zip(names, r["beta"])},
        "bse": {t: float(b) for t, b in zip(names, r["se"])},
        "tvalues": {t: float(b) for t, b in zip(names, r["t"])},
        "pvalues": {t: float(b) for t, b in zip(names, r["p"])},
        "cov": r["cov"],
    }


def write_model(name: str, exposure: list[str], controls: list[str], role: str, by_outcome: dict) -> None:
    outdir = OUT / name
    outdir.mkdir(parents=True, exist_ok=True)
    payload = {
        "model": name,
        "role": role,
        "exposure": exposure,
        "controls": controls,
        "fe": FE,
        "cluster": "date",
        "outcomes": OUTCOMES,
        "results": {oc: {k: v for k, v in res.items() if k != "cov"} for oc, res in by_outcome.items()},
    }
    (outdir / "results.json").write_text(json.dumps(payload, indent=1) + "\n")


def replication_check(replication_y: dict) -> dict:
    old = pd.read_csv(OLD)
    old = old[old["model"] == "main"].set_index("term")["estimate"]
    missing = [t for t in replication_y["params"] if t not in old.index]
    if missing:
        raise SystemExit(f"replication terms missing from Signed Revision main: {missing}")
    diffs = {t: abs(b - float(old.loc[t])) for t, b in replication_y["params"].items()}
    max_diff = float(max(diffs.values()))
    tolerance = float(CFG["validation"]["I0_tolerance"])
    return {
        "compared_to": "Baseline Regression M2 intensive margin/Signed Revision/output/coefficients.csv",
        "compared_model": "main",
        "outcome": "Y",
        "n_terms": len(diffs),
        "max_abs_diff": max_diff,
        "tolerance": tolerance,
        "passed": bool(max_diff < tolerance),
        "n": replication_y["n"],
        "controls": REPLICATION_CONTROLS,
    }


def main() -> None:
    check_config()
    df = pd.read_csv(SAMPLE, parse_dates=["date"])
    for lab in LB[1:]:
        df[f"Lbin_{lab}"] = (df["Lbin"].astype(str) == lab).astype(int)
    print(f"n={len(df)} dates={df['date'].nunique()} du={int(df.Du.sum())} dd={int(df.Dd.sum())}")
    print("main state:", df["rt_state2"].value_counts().to_dict())
    print("ladder controls:", CONTROLS)
    print("replication controls:", REPLICATION_CONTROLS)

    replication = {
        oc: fit(df, oc, REPLICATION_EXPOSURE, controls=REPLICATION_CONTROLS) for oc in OUTCOMES
    }
    validation = replication_check(replication["Y"])
    print(f"I0 validation: max|diff|={validation['max_abs_diff']:.3e} passed={validation['passed']}")
    if not validation["passed"]:
        raise SystemExit("I0 does not reproduce intensive M2; aborting before the state ladder")

    all_res = {REPLICATION_NAME: replication}
    write_model(REPLICATION_NAME, REPLICATION_EXPOSURE, REPLICATION_CONTROLS, "replication", replication)
    for name, exposure in LADDER.items():
        by_outcome = {oc: fit(df, oc, exposure) for oc in OUTCOMES}
        all_res[name] = by_outcome
        write_model(name, exposure, CONTROLS, "state_ladder", by_outcome)
        print(f"{name}: n={by_outcome['Y']['n']} dates={by_outcome['Y']['dates']}")

    coeff_rows = []
    for model, by_outcome in all_res.items():
        for outcome, r in by_outcome.items():
            for t in r["names"]:
                coeff_rows.append({
                    "model": model, "outcome": outcome, "term": t,
                    "estimate": r["params"][t], "se": r["bse"][t],
                    "t": r["tvalues"][t], "p": r["pvalues"][t],
                    "n": r["n"], "dates": r["dates"],
                })
    pd.DataFrame(coeff_rows).to_csv(OUT / "coefficients_all.csv", index=False)
    (OUT / "i0_validation.json").write_text(json.dumps(validation, indent=1) + "\n")

    dir_rows = []
    i2_exposure = LADDER["I2_state_interactions"]
    for direction, sub in [("Du", df[df.Du == 1]), ("Dd", df[df.Dd == 1])]:
        r = fit(sub, "Y", i2_exposure)
        for t in ["Zcumplus", "Zcumminus", "state_high", "state_x_Zplus", "state_x_Zminus"]:
            dir_rows.append({
                "direction": direction, "term": t,
                "estimate": r["params"][t], "se": r["bse"][t],
                "t": r["tvalues"][t], "p": r["pvalues"][t],
                "n": r["n"], "dates": r["dates"],
            })
    pd.DataFrame(dir_rows).to_csv(OUT / "direction_composition.csv", index=False)

    rows = []
    for model in ["I0_state_baseline", "I1_state_main", "I2_state_interactions"]:
        for outcome in OUTCOMES:
            r = all_res[model][outcome]
            for t in [x for x in r["names"] if x.startswith("state") or x.startswith("Zcum")]:
                rows.append({
                    "model": model, "outcome": outcome, "term": t,
                    "estimate": r["params"][t], "se": r["bse"][t],
                    "t": r["tvalues"][t], "p": r["pvalues"][t], "n": r["n"],
                })
    pd.DataFrame(rows).to_csv(OUT / "state_interactions.csv", index=False)

    record = {
        "run_at": datetime.now().isoformat(timespec="seconds"),
        "python": sys.version.split()[0],
        "command": "code/run_models.py",
        "sample": str(SAMPLE.relative_to(ROOT)),
        "sample_sha256": sha256(SAMPLE),
        "sample_n": int(len(df)),
        "sample_dates": int(df["date"].nunique()),
        "specs_sha256": sha256(SPEC_PATH),
        "code_sha256": sha256(Path(__file__).resolve()),
        "ladder_controls": CONTROLS,
        "replication_controls": REPLICATION_CONTROLS,
        "i0_validation": validation,
        "limitation": "State-ladder estimates exclude vol_z. I0_intensive_m2 includes vol_z and is the replication check only.",
    }
    (OUT / "run_record.json").write_text(json.dumps(record, indent=1) + "\n")

    print("\nI0 replication (Y, with vol_z):")
    r = replication["Y"]
    print("  " + " ".join(f"{t}={r['params'][t]:.2f}(t={r['tvalues'][t]:.2f})" for t in ["Zcumplus", "Zcumminus"]))
    print("\nState baseline (no vol_z):")
    for outcome in OUTCOMES:
        r = all_res["I0_state_baseline"][outcome]
        print(f"  {outcome}: " + " ".join(
            f"{t}={r['params'][t]:.2f}(t={r['tvalues'][t]:.2f})" for t in ["Zcumplus", "Zcumminus"]))
    print("\nI1 state main:")
    for outcome in OUTCOMES:
        r = all_res["I1_state_main"][outcome]
        print(f"  {outcome}: state={r['params']['state_high']:.2f} (t={r['tvalues']['state_high']:.2f})")
    print("\nI2 state x FD:")
    for outcome in OUTCOMES:
        r = all_res["I2_state_interactions"][outcome]
        print(f"  {outcome}: state={r['params']['state_high']:.2f} "
              f"state*Z+={r['params']['state_x_Zplus']:.2f} (t={r['tvalues']['state_x_Zplus']:.2f}) "
              f"state*Z-={r['params']['state_x_Zminus']:.2f} (t={r['tvalues']['state_x_Zminus']:.2f})")
    print("\nI3 kink x state (Y):")
    r = all_res["I3_kink_extension"]["Y"]
    for t in ["Wminus", "Xminus", "state_high", "state_x_Wminus", "state_x_Xminus"]:
        print(f"  {t}={r['params'][t]:.3f} (t={r['tvalues'][t]:.2f}, p={r['pvalues'][t]:.3f})")
    print(f"\nsaved {OUT}")


if __name__ == "__main__":
    main()
