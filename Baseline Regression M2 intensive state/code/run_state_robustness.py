#!/usr/bin/env python3
"""I1/I2 robustness across alternative state measurements (no HMM in main table).

The saved output/results/spline/state_robustness.csv is the run from when a
missing early-quarter state was still filled from the previous quarter
(n = 4,398; main I1 on Y is -18.81). The current sample leaves those days
missing. A new run dropna's state_high and would replace that file.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("rm", BASE / "code/run_models.py")
rm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rm)
rm.check_config()

df = rm.attach_duration(pd.read_csv(BASE / "output/intensive_state_sample.csv.gz", parse_dates=["date"]))

states = {
    "main_rt_state2": "state_high",
    "lag_state2": "lag_high",
    "expanding_state2": "exp_high",
    "hmm_q_top30": "hmm_high",
    "lag20_state2": "lag20_high",
}
rows = []
# Quarter-level states are absorbed by decision_quarter FE; only their
# interactions with Z are identified. Exp-state varies within quarter (qtd vol).
QUARTER_LEVEL = {"lag_state2", "hmm_q_top30", "lag20_state2"}
for label, col in states.items():
    df["S"] = df[col].astype(float)
    df["S_Zplus"] = df["S"] * df["Zcumplus"]
    df["S_Zminus"] = df["S"] * df["Zcumminus"]
    models = [("I1", ["Zcumplus", "Zcumminus", "S"])] if label not in QUARTER_LEVEL else []
    exposure_i2 = ["Zcumplus", "Zcumminus"]
    if label not in QUARTER_LEVEL:
        exposure_i2.append("S")
    exposure_i2 += ["S_Zplus", "S_Zminus"]
    models.append(("I2", exposure_i2))
    for model, exposure in models:
        for oc in ["Y", "absY"]:
            r = rm.fit(df, oc, exposure)
            if model == "I1":
                terms = ["S"]
            elif label in QUARTER_LEVEL:
                terms = ["S_Zplus", "S_Zminus"]
            else:
                terms = ["S", "S_Zplus", "S_Zminus"]
            for term in terms:
                rows.append({"state": label, "model": model, "outcome": oc, "term": term,
                             "estimate": r["params"][term], "se": r["bse"][term],
                             "t": r["tvalues"][term], "p": r["pvalues"][term],
                             "n": r["n"], "dates": r["dates"],
                             "note": "S main absorbed by quarter FE" if label in QUARTER_LEVEL else ""})
out = pd.DataFrame(rows)
rm.OUT_SPLINE.mkdir(parents=True, exist_ok=True)
out.to_csv(rm.OUT_SPLINE / "state_robustness.csv", index=False)
record = {
    "controls": rm.CONTROLS,
    "duration": "spline",
    "duration_terms": rm.SPLINE,
    "note": "Same controls and L spline as the state ladder. vol_z is excluded. Lbin is not used.",
}
(rm.OUT_SPLINE / "state_robustness_record.json").write_text(json.dumps(record, indent=1) + "\n")
print("controls:", rm.CONTROLS)
print("duration:", rm.SPLINE)
print(out.to_string(index=False))
