#!/usr/bin/env python3
"""Build the D=1 intensive sample with quarterly volatility states."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

MODULE = Path(__file__).resolve().parents[1]
ROOT = MODULE.parent
CFG = json.loads((MODULE / "config/specs.json").read_text())
SOURCE = ROOT / CFG["source_sample"]
M2_PARENT = ROOT / CFG["m2_parent"]
QSTATE = ROOT / CFG["quarterly_state"]
QSTATE_Q = ROOT / CFG["quarterly_state_quarters"]
HMM_Q = ROOT / CFG["hmm_quarterly_state"]
OUT = MODULE / "output"
OUT.mkdir(parents=True, exist_ok=True)

KEYS = ["date", "company", "target_id"]
MIN_QTD = 10


def expanding_state(df: pd.DataFrame, q: pd.DataFrame) -> pd.Series:
    """Top-30% cutoff from prior quarters only; fallback to lag state."""
    q = q[["quarter", "full_vol_bp"]].sort_values("quarter").reset_index(drop=True)
    cut = {}
    for i, row in q.iterrows():
        prior = q.loc[: i - 1, "full_vol_bp"].dropna()
        cut[row["quarter"]] = float(prior.quantile(0.70)) if len(prior) >= 8 else np.nan
    cutoff = df["quarter"].map(cut)
    fallback = df["lag_state2"]
    return pd.Series(
        np.where(df["qtd_vol_bp"].isna(), fallback,
                 np.where(df["qtd_vol_bp"] > cutoff, "high", "low")),
        index=df.index,
    )


def main() -> None:
    src = pd.read_csv(SOURCE, parse_dates=["date"])
    if src.duplicated(KEYS).any():
        raise ValueError("source sample key not unique")
    m2 = pd.read_csv(M2_PARENT, usecols=KEYS + ["L", "Zcum"],
                     parse_dates=["date"])
    if m2.duplicated(KEYS).any():
        raise ValueError("M2 parent key not unique")
    df = src.merge(m2, on=KEYS, how="left", validate="one_to_one")
    if df[["L", "Zcum"]].isna().any().any():
        raise ValueError("missing L/Zcum after M2 merge")

    state = pd.read_csv(QSTATE, parse_dates=["date"])
    state = state[["date", "quarter", "qtd_vol_bp", "n_prev", "rt_state2", "lag_state2", "state2_lag20"]]
    if state.duplicated(["date"]).any():
        raise ValueError("state date not unique")
    df = df.merge(state, on="date", how="left", validate="many_to_one")
    if df["rt_state2"].isna().any():
        raise ValueError("missing rt_state2 for D=1 sample")
    if df["quarter"].isna().any():
        raise ValueError("missing quarter after state merge")

    hq = pd.read_csv(HMM_Q, usecols=["quarter", "hmm_q_top30"])
    df = df.merge(hq, left_on="decision_quarter", right_on="quarter",
                  how="left", validate="many_to_one", suffixes=("", "_hmm"))
    if df["hmm_q_top30"].isna().any():
        raise ValueError("missing HMM quarterly state")

    qq = pd.read_csv(QSTATE_Q, usecols=["quarter", "full_vol_bp"])
    df["exp_state2"] = expanding_state(df, qq)
    if df["exp_state2"].isna().any():
        raise ValueError("missing expanding state")

    # Fewer than 10 prior returns: this quarter's state is not yet observed.
    # Do not fill high/low from the previous quarter.
    observed = df["n_prev"] >= MIN_QTD
    df["state_high"] = pd.Series(np.where(observed, (df["rt_state2"] == "high").astype(float), np.nan), index=df.index)
    df.loc[~observed, "rt_state2"] = np.nan
    df["lag_high"] = (df["lag_state2"] == "high").astype(float)
    df["exp_high"] = (df["exp_state2"] == "high").astype(float)
    df["hmm_high"] = (df["hmm_q_top30"] == "high").astype(float)
    df["lag20_high"] = (df["state2_lag20"] == "high").astype(float)

    df["state_x_Zplus"] = df["state_high"] * df["Zcumplus"]
    df["state_x_Zminus"] = df["state_high"] * df["Zcumminus"]
    df["absY"] = df["Y"].abs()
    lo, hi = df["Y"].quantile([.01, .99])
    df["Y_winsor"] = df["Y"].clip(lo, hi)

    audit = {
        "n": int(len(df)), "dates": int(df["date"].nunique()),
        "du": int(df["Du"].sum()), "dd": int(df["Dd"].sum()),
        "first": str(df["date"].min().date()), "last": str(df["date"].max().date()),
        "min_qtd": MIN_QTD,
        "state_missing_n": int((~observed).sum()),
        "state_missing_dates": int(df.loc[~observed, "date"].nunique()),
        "main_state_counts": df["rt_state2"].value_counts(dropna=True).to_dict(),
        "lag_state_counts": df["lag_state2"].value_counts().to_dict(),
        "exp_state_counts": df["exp_state2"].value_counts().to_dict(),
        "hmm_state_counts": df["hmm_q_top30"].value_counts().to_dict(),
        "winsor_bounds": {"p1": float(lo), "p99": float(hi)},
        "merge_keys": KEYS,
    }
    (OUT / "state_sample_audit.json").write_text(json.dumps(audit, indent=1))
    df.to_csv(OUT / "intensive_state_sample.csv.gz", index=False, compression="gzip")
    print(json.dumps(audit, indent=1))
    print(f"saved {OUT / 'intensive_state_sample.csv.gz'}")


if __name__ == "__main__":
    main()
