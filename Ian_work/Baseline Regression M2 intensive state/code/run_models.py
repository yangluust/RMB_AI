#!/usr/bin/env python3
"""Estimate the Lbin replication and the spline-L state ladder.

I0_intensive_m2 keeps Lbin and vol_z and must match Signed Revision main.
The state ladder replaces Lbin with the C-kink natural cubic spline in L
and excludes vol_z. See config/specs.json and REGRESSION_SPECIFICATION.md.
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
OUT_REPLICATION = OUT / "replication_lbin"
OUT_SPLINE = OUT / "spline"
OLD = ROOT / "Baseline Regression M2 intensive margin/Signed Revision/output/coefficients.csv"
SPEC_PATH = MODULE / "config/specs.json"
SPLINE_SOURCE = ROOT / CFG["duration"]["spline_source"]

FE = CFG["fixed_effects"]
CONTROLS = CFG["controls"]
REPLICATION_CONTROLS = CFG["replication_controls"]
LB = ["1-10", "11-15", "16-21", "22-42", "43-63", "64-105", "106-147", "148+"]
LBD = [f"Lbin_{x}" for x in LB[1:]]
SPLINE = list(CFG["duration"]["spline_columns"])
LADDER_NAMES = [
    "I0_state_baseline",
    "I1_state_main",
    "I2_state_interactions",
]
LADDER = {name: CFG["models"][name] for name in LADDER_NAMES}
REPLICATION_NAME = CFG["replication_model"]
REPLICATION_EXPOSURE = CFG["models"][REPLICATION_NAME]
OUTCOMES = ["Y", "absY"]
KEYS = ["date", "company", "target_id"]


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
    duration = CFG["duration"]
    if duration["replication"] != "lbin" or duration["ladder"] != "spline":
        raise SystemExit("duration split must stay lbin replication and spline ladder")
    if duration["spline_internal_knots"] != [10, 30, 70, 150]:
        raise SystemExit("spline knots must stay 10, 30, 70, 150")
    if SPLINE != [f"L_spline_{i}" for i in range(1, 6)]:
        raise SystemExit("spline columns must stay L_spline_1..5")
    if not SPLINE_SOURCE.is_file():
        raise SystemExit(f"spline source missing: {SPLINE_SOURCE}")


def attach_duration(df: pd.DataFrame) -> pd.DataFrame:
    """Add Lbin dummies and the prebuilt C-kink spline columns."""
    out = df.copy()
    for lab in LB[1:]:
        out[f"Lbin_{lab}"] = (out["Lbin"].astype(str) == lab).astype(int)
    if any(col not in out.columns for col in SPLINE):
        spline = pd.read_csv(SPLINE_SOURCE, usecols=KEYS + SPLINE, parse_dates=["date"])
        n0 = len(out)
        out = out.merge(spline, on=KEYS, how="left", validate="one_to_one")
        if len(out) != n0 or out[SPLINE].isna().any().any():
            raise SystemExit("spline columns did not match every intensive-sample row")
    return out


def fit(df: pd.DataFrame, outcome: str, exposure: list[str], controls=None, duration=None) -> dict:
    use_controls = CONTROLS if controls is None else list(controls)
    duration_terms = list(SPLINE if duration is None else duration)
    terms = list(exposure) + duration_terms + use_controls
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
        "duration": duration_terms,
        "params": {t: float(b) for t, b in zip(names, r["beta"])},
        "bse": {t: float(b) for t, b in zip(names, r["se"])},
        "tvalues": {t: float(b) for t, b in zip(names, r["t"])},
        "pvalues": {t: float(b) for t, b in zip(names, r["p"])},
        "cov": r["cov"],
    }


def write_model(folder: Path, name: str, exposure: list[str], controls: list[str],
                duration_name: str, role: str, by_outcome: dict) -> None:
    outdir = folder / name
    outdir.mkdir(parents=True, exist_ok=True)
    payload = {
        "model": name,
        "role": role,
        "exposure": exposure,
        "duration": duration_name,
        "duration_terms": by_outcome["Y"]["duration"],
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
        "duration": "lbin",
    }


def coefficient_rows(all_res: dict) -> list[dict]:
    rows = []
    for model, by_outcome in all_res.items():
        for outcome, r in by_outcome.items():
            for t in r["names"]:
                rows.append({
                    "model": model, "outcome": outcome, "term": t,
                    "estimate": r["params"][t], "se": r["bse"][t],
                    "t": r["tvalues"][t], "p": r["pvalues"][t],
                    "n": r["n"], "dates": r["dates"],
                })
    return rows


def main() -> None:
    check_config()
    df = attach_duration(pd.read_csv(SAMPLE, parse_dates=["date"]))
    print(f"n={len(df)} dates={df['date'].nunique()} du={int(df.Du.sum())} dd={int(df.Dd.sum())}")
    print("main state:", df["rt_state2"].value_counts().to_dict())
    print("ladder duration: spline", SPLINE)
    print("replication duration: lbin")

    replication = {
        oc: fit(df, oc, REPLICATION_EXPOSURE, controls=REPLICATION_CONTROLS, duration=LBD)
        for oc in OUTCOMES
    }
    validation = replication_check(replication["Y"])
    print(f"I0 validation: max|diff|={validation['max_abs_diff']:.3e} passed={validation['passed']}")
    if not validation["passed"]:
        raise SystemExit("I0 does not reproduce intensive M2; aborting before the spline ladder")

    OUT_REPLICATION.mkdir(parents=True, exist_ok=True)
    write_model(OUT_REPLICATION, REPLICATION_NAME, REPLICATION_EXPOSURE, REPLICATION_CONTROLS,
                "lbin", "replication", replication)
    pd.DataFrame(coefficient_rows({REPLICATION_NAME: replication})).to_csv(
        OUT_REPLICATION / "coefficients.csv", index=False)
    (OUT_REPLICATION / "i0_validation.json").write_text(json.dumps(validation, indent=1) + "\n")

    ladder = df[df["state_high"].notna()].copy()
    if ladder["n_prev"].min() < 10:
        raise SystemExit("state ladder includes dates with fewer than 10 prior returns")
    print(f"state observed: n={len(ladder)} dates={ladder['date'].nunique()} "
          f"dropped={len(df) - len(ladder)}")

    all_res = {}
    for name, exposure in LADDER.items():
        by_outcome = {oc: fit(ladder, oc, exposure) for oc in OUTCOMES}
        all_res[name] = by_outcome
        write_model(OUT_SPLINE, name, exposure, CONTROLS, "spline", "state_ladder", by_outcome)
        print(f"{name}: n={by_outcome['Y']['n']} dates={by_outcome['Y']['dates']}")

    pd.DataFrame(coefficient_rows(all_res)).to_csv(OUT_SPLINE / "coefficients_all.csv", index=False)

    dir_rows = []
    i2_exposure = LADDER["I2_state_interactions"]
    for direction, sub in [("Du", ladder[ladder.Du == 1]), ("Dd", ladder[ladder.Dd == 1])]:
        r = fit(sub, "Y", i2_exposure)
        for t in ["Zcumplus", "Zcumminus", "state_high", "state_x_Zplus", "state_x_Zminus"]:
            dir_rows.append({
                "direction": direction, "term": t,
                "estimate": r["params"][t], "se": r["bse"][t],
                "t": r["tvalues"][t], "p": r["pvalues"][t],
                "n": r["n"], "dates": r["dates"],
            })
    pd.DataFrame(dir_rows).to_csv(OUT_SPLINE / "direction_composition.csv", index=False)

    # |Y| on Y>0 equals Y; |Y| on Y<0 equals -Y.
    abs_models = [
        "I0_state_baseline",
        "I1_state_main",
        "I2_state_interactions",
    ]
    abs_rows = []
    for group, mask in [("positive", ladder["Du"] == 1), ("negative", ladder["Dd"] == 1)]:
        sub = ladder.loc[mask].copy()
        sign = 1.0 if group == "positive" else -1.0
        for name in abs_models:
            exposure = LADDER[name]
            r_abs = fit(sub, "absY", exposure)
            r_y = fit(sub, "Y", exposure)
            gap = max(abs(r_abs["params"][t] - sign * r_y["params"][t]) for t in r_abs["params"])
            if gap > 1e-8:
                raise SystemExit(f"|Y| identity failed: {group} {name} max|diff|={gap}")
            for t in r_abs["names"]:
                abs_rows.append({
                    "group": group, "model": name, "outcome": "absY", "term": t,
                    "estimate": r_abs["params"][t], "se": r_abs["bse"][t],
                    "t": r_abs["tvalues"][t], "p": r_abs["pvalues"][t],
                    "n": r_abs["n"], "dates": r_abs["dates"],
                })
            print(f"abs {group} {name}: n={r_abs['n']} dates={r_abs['dates']} identity=0")
    pd.DataFrame(abs_rows).to_csv(OUT_SPLINE / "absolute_direction.csv", index=False)

    rows = []
    for model in ["I0_state_baseline", "I1_state_main", "I2_state_interactions"]:
        for outcome in OUTCOMES:
            r = all_res[model][outcome]
            keep = [x for x in r["names"] if x.startswith(("state", "Zcum"))]
            for t in keep:
                rows.append({
                    "model": model, "outcome": outcome, "term": t,
                    "estimate": r["params"][t], "se": r["bse"][t],
                    "t": r["tvalues"][t], "p": r["pvalues"][t], "n": r["n"],
                })
    pd.DataFrame(rows).to_csv(OUT_SPLINE / "state_interactions.csv", index=False)

    record = {
        "run_at": datetime.now().isoformat(timespec="seconds"),
        "python": sys.version.split()[0],
        "command": "code/run_models.py",
        "sample": str(SAMPLE.relative_to(ROOT)),
        "sample_sha256": sha256(SAMPLE),
        "sample_n": int(len(df)),
        "sample_dates": int(df["date"].nunique()),
        "spline_source": str(SPLINE_SOURCE.relative_to(ROOT)),
        "spline_source_sha256": sha256(SPLINE_SOURCE),
        "spline_internal_knots": CFG["duration"]["spline_internal_knots"],
        "specs_sha256": sha256(SPEC_PATH),
        "code_sha256": sha256(Path(__file__).resolve()),
        "ladder_controls": CONTROLS,
        "ladder_duration": "spline",
        "replication_controls": REPLICATION_CONTROLS,
        "replication_duration": "lbin",
        "i0_validation": validation,
        "limitation": "The spline ladder excludes vol_z. I0_intensive_m2 keeps Lbin and vol_z and is the replication check only.",
    }
    (OUT / "run_record.json").write_text(json.dumps(record, indent=1) + "\n")

    print("\nI0 replication (Y, Lbin, with vol_z):")
    r = replication["Y"]
    print("  " + " ".join(f"{t}={r['params'][t]:.2f}(t={r['tvalues'][t]:.2f})" for t in ["Zcumplus", "Zcumminus"]))
    print("\nSpline baseline (no vol_z):")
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
    print(f"\nsaved {OUT}")


if __name__ == "__main__":
    main()
