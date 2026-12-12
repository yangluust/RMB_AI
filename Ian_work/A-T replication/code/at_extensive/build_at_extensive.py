#!/usr/bin/env python3
"""Advisor's daily Against-Trust (A-T) extensive check on the CNY/USD panel.

Main specification (user-confirmed 2026-11-16):
  A-T_t = alpha + beta * level_dev_{t-1} + rho * A-T_{t-1}
          + g1 * dln_market_{t-1} + g2 * dln_basket_{t-1}
          + year FE + e_t

A-T is row-level: (Against rows - Trust rows) / active institution-target rows
on day t. One company revising two targets counts as two rows. Main sample
keeps days with at least one revision; the all-days version keeps zero-revision
days as A-T = 0. White HC1 standard errors.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = ROOT / "config/at_extensive.json"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_config(path: Path) -> dict:
    path = path.resolve()
    cfg = json.loads(path.read_text())
    try:
        cfg["_config_path"] = str(path.relative_to(ROOT))
    except ValueError:
        cfg["_config_path"] = str(path)
    return cfg


def build_daily(cfg: dict) -> pd.DataFrame:
    s = cfg["sample"]
    tol = float(cfg["revision_tolerance"])
    au = pd.read_csv(
        ROOT / cfg["inputs"]["audited_panel"],
        usecols=["date", "company", "target_id", "forecast_level",
                 "forecast_level_lag1", "forecast_level_prior_audited",
                 "revision_level_audited", "revision_event_audited",
                 "horizon_fixing_days"],
    )
    au["date"] = pd.to_datetime(au["date"])
    au = au[(au["date"] >= s["start"]) & (au["date"] <= s["end"])].copy()
    au = au[au["horizon_fixing_days"] <= s["max_horizon_fixing_days"]]
    au = au[au["forecast_level"].notna() & au["forecast_level_prior_audited"].notna()].copy()
    au["up"] = au["revision_level_audited"] > tol
    au["down"] = au["revision_level_audited"] < -tol
    au["revision"] = au["up"] | au["down"]

    dates = pd.DataFrame({"date": np.sort(au["date"].unique())})

    lev = pd.read_excel(ROOT / cfg["inputs"]["level_deviation"])
    lev["date"] = pd.to_datetime(lev["Date"])
    lev = lev[["date", "level_CPR_deviation"]].rename(columns={"level_CPR_deviation": "level_dev"})
    dates = dates.merge(lev, on="date", how="left").sort_values("date").reset_index(drop=True)
    dates["level_dev_lag1"] = dates["level_dev"].shift(cfg["lags"]["deviation_fixing_days"])

    dc = pd.read_csv(
        ROOT / cfg["inputs"]["daily_controls"],
        usecols=["date", "market_previous_log_change", "basket_previous_log_change"],
    )
    dc["date"] = pd.to_datetime(dc["date"])
    dc = dc.rename(columns={"market_previous_log_change": "dln_market_lag1",
                            "basket_previous_log_change": "dln_basket_lag1"})
    dates = dates.merge(dc, on="date", how="left")

    daily = au.groupby("date").agg(active=("revision", "size"),
                                   up=("up", "sum"),
                                   down=("down", "sum")).reset_index()
    daily["revisions"] = daily["up"] + daily["down"]
    daily = daily.merge(dates, on="date", how="left").sort_values("date").reset_index(drop=True)

    # classification needs the lagged deviation
    valid = daily["level_dev_lag1"].notna()
    daily["against"] = np.nan
    daily["trust"] = np.nan
    pos = valid & (daily["level_dev_lag1"] > 0)
    neg = valid & (daily["level_dev_lag1"] < 0)
    daily.loc[pos, "against"] = daily.loc[pos, "down"]
    daily.loc[pos, "trust"] = daily.loc[pos, "up"]
    daily.loc[neg, "against"] = daily.loc[neg, "up"]
    daily.loc[neg, "trust"] = daily.loc[neg, "down"]
    daily["a_minus_t"] = (daily["against"] - daily["trust"]) / daily["active"]
    daily.loc[~valid, "a_minus_t"] = np.nan
    daily["a_minus_t_lag1"] = daily["a_minus_t"].shift(cfg["lags"]["a_minus_t_fixing_days"])
    daily["year"] = daily["date"].dt.year
    daily["revision_day"] = daily["revisions"] > 0
    daily["dev_sign"] = np.where(daily["level_dev_lag1"] > 0, "positive",
                                 np.where(daily["level_dev_lag1"] < 0, "negative", "zero"))
    return daily


def fit(df: pd.DataFrame, cfg: dict, label: str) -> dict:
    d = df.copy()
    d["year"] = d["year"].astype(int)
    model = smf.ols(
        "a_minus_t ~ level_dev_lag1 + a_minus_t_lag1 + dln_market_lag1 + dln_basket_lag1 + C(year)",
        data=d,
    ).fit(cov_type=cfg["cov_type"])
    return {
        "label": label,
        "n": int(model.nobs),
        "r2": float(model.rsquared),
        "cov_type": cfg["cov_type"],
        "start": str(d["date"].min().date()),
        "end": str(d["date"].max().date()),
        "mean_a_minus_t": float(d["a_minus_t"].mean()),
        "share_revision_days": float(d["revision_day"].mean()),
        "params": {k: float(v) for k, v in model.params.items()},
        "bse": {k: float(v) for k, v in model.bse.items()},
        "tvalues": {k: float(v) for k, v in model.tvalues.items()},
        "pvalues": {k: float(v) for k, v in model.pvalues.items()},
    }


def main(config_path: Path) -> None:
    config_path = config_path.resolve()
    cfg = load_config(config_path)
    daily = build_daily(cfg)
    out = ROOT / cfg["output_dir"]
    out.mkdir(parents=True, exist_ok=True)

    controls = ["level_dev_lag1", "a_minus_t_lag1", "dln_market_lag1", "dln_basket_lag1"]
    base = daily[daily["level_dev_lag1"].notna() & daily["level_dev_lag1"].ne(0)
                & daily[controls].notna().all(axis=1)].copy()
    main_sample = base[base["revision_day"]].copy()
    all_sample = base.copy()

    models = {}
    for suffix, frame in [("main", main_sample), ("alldays", all_sample)]:
        models[f"full_{suffix}"] = fit(frame, cfg, f"full_{suffix}")
        models[f"neg_{suffix}"] = fit(frame[frame["level_dev_lag1"] < 0], cfg, f"neg_{suffix}")
        models[f"pos_{suffix}"] = fit(frame[frame["level_dev_lag1"] > 0], cfg, f"pos_{suffix}")

    daily.to_csv(out / "daily_at_panel.csv", index=False)
    coef_rows = []
    for label, m in models.items():
        for term in m["params"]:
            coef_rows.append({"model": label, "term": term, "estimate": m["params"][term],
                              "se": m["bse"][term], "t": m["tvalues"][term],
                              "p": m["pvalues"][term], "n": m["n"]})
    pd.DataFrame(coef_rows).to_csv(out / "coefficients.csv", index=False)

    results = {
        "spec": {
            "dependent": "A-T = (Against rows - Trust rows)/active institution-target rows",
            "sample": cfg["sample"],
            "main_sample": "days with >=1 revision",
            "robustness_sample": "all days with controls; zero-revision days A-T=0",
            "deviation": "advisor level_CPR_deviation (CNY), t-1",
            "controls": "A-T(t-1), dln_market(t-1), dln_basket(t-1), year FE",
            "cov_type": cfg["cov_type"],
        },
        "counts": {
            "days_total": int(len(daily)),
            "days_with_controls_and_lag": int(len(base)),
            "revision_days_main": int(len(main_sample)),
            "zero_revision_days": int((base["revision_day"] == 0).sum()),
            "mean_active_rows_per_day": float(base["active"].mean()),
            "mean_a_minus_t_main": float(main_sample["a_minus_t"].mean()),
        },
        "models": models,
        "limitations": [
            "2017-2021 only; the advisor's 2016 and 114-forecaster/31-target sample is not covered.",
            "h <= 252 only; all horizons are not covered.",
            "A-T denominator and level are user-confirmed choices, not documented in the deck.",
            "Market and basket controls use t-1; the deck's exact timing is undocumented.",
            "Conditional associations; no causal or real-time claim.",
        ],
    }
    (out / "results.json").write_text(json.dumps(results, indent=1))
    meta = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "command": "python3.13 code/at_extensive/build_at_extensive.py --config config/at_extensive.json",
        "config": cfg,
        "config_sha256": sha256(config_path),
        "code_sha256": sha256(Path(__file__)),
        "inputs": {k: {"path": v, "sha256": sha256(ROOT / v)} for k, v in cfg["inputs"].items()},
        "python": "3.13",
        "packages": {"pandas": pd.__version__, "numpy": np.__version__},
        "randomness": "none",
    }
    (out / "run_metadata.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(results["counts"], indent=1))
    for label in ["full_main", "neg_main", "pos_main", "full_alldays"]:
        m = models[label]
        print(f"{label}: beta={m['params']['level_dev_lag1']:.4f} t={m['tvalues']['level_dev_lag1']:.2f} N={m['n']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    args = parser.parse_args()
    main(args.config)
