#!/usr/bin/env python3
"""Build authorized quarter/horizon FE disagreement; see ../docs/build_forecast_disagreement.md."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from fe_standardization import standardize
from protection_audit import audit_protected_assets


BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[1]
CONFIG_PATH = BASE / "config" / "forecast_disagreement.json"
OUTPUT = BASE / "output"
INPUT_PANEL = ROOT / "Replica of Issac‘s 2.5——Prediction influenced by volatility/Consensus Alignment/output/consensus_alignment_panel_h252.csv.gz"
INPUT_METADATA = ROOT / "Replica of Issac‘s 2.5——Prediction influenced by volatility/Consensus Alignment/output/consensus_alignment_metadata.json"
STATES = ["low", "mid", "high"]
COLORS = {"low": "#2D6283", "mid": "#8A9099", "high": "#C74D4D"}
MARKERS = {"low": "o", "mid": "s", "high": "^"}


def sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_config(*, path: Path) -> dict[str, object]:
    config = json.loads(path.read_text(encoding="utf-8"))
    if config["sample"]["start_quarter"] != "2016Q1" or config["sample"]["end_quarter"] != "2021Q4":
        raise ValueError("This builder expects the confirmed 2016Q1–2021Q4 sample")
    if config["horizon_main"] != "horizon_month_21d" or config["fixed_effects"] != ["quarter", "horizon_month_21d"]:
        raise ValueError("Forecast Disagreement requires quarter and horizon FE without institution or target FE")
    return config


def load_panel(config: dict[str, object]) -> tuple[pd.DataFrame, str, str]:
    input_path = ROOT / config["input_panel"]
    input_hash = sha256_file(input_path)
    panel = pd.read_csv(input_path, compression="gzip", low_memory=False)
    required = {
        "date", "target_id", "company", "forecast_log_lag1", "horizon_fixing_days",
        "horizon_month_21d", "risk_set_observed", "px_close_1d_volatility_20d_lag1_fixing_day",
    }
    missing = sorted(required.difference(panel.columns))
    if missing:
        raise ValueError(f"Consensus Alignment panel missing columns: {missing}")
    panel["date"] = pd.to_datetime(panel["date"], errors="raise")
    panel["quarter"] = panel["date"].dt.to_period("Q").astype(str)
    keep = (
        panel["quarter"].between(config["sample"]["start_quarter"], config["sample"]["end_quarter"])
        & panel["horizon_fixing_days"].le(config["sample"]["max_horizon_fixing_days"])
        & panel["risk_set_observed"].astype(bool)
        & panel["forecast_log_lag1"].notna()
    )
    panel = panel.loc[keep].copy().reset_index(drop=True)
    if panel.empty or panel.duplicated(["date", "company", "target_id"]).any():
        raise ValueError("Disagreement input is empty or has duplicate date × institution × target rows")
    metadata_hash = sha256_file(ROOT / config["input_metadata"])
    return panel, input_hash, metadata_hash


def build_cells(panel: pd.DataFrame, config: dict[str, object]) -> tuple[pd.DataFrame, pd.DataFrame, float, float]:
    panel = panel.drop(columns=["volatility_state_tminus1"], errors="ignore")
    source_volatility = panel[["date", config["volatility_source"]]]
    if source_volatility.groupby("date")[config["volatility_source"]].nunique(dropna=False).gt(1).any():
        raise ValueError("Conflicting observation-date volatility values")
    date_volatility = source_volatility.drop_duplicates("date")
    if date_volatility.groupby("date", observed=True)[config["volatility_source"]].nunique(dropna=False).gt(1).any():
        raise ValueError("Volatility is not unique at the observation-date level")
    # Preserve the active construction's usable-date convention.
    date_volatility = date_volatility.dropna(subset=[config["volatility_source"]]).copy()
    q25, q75 = date_volatility[config["volatility_source"]].quantile(config["volatility_state_quantiles"])
    date_volatility["volatility_state_tminus1"] = np.select(
        [date_volatility[config["volatility_source"]].le(q25), date_volatility[config["volatility_source"]].gt(q75)],
        ["low", "high"], default="mid",
    )
    usable = panel.merge(date_volatility[["date", "volatility_state_tminus1"]], on="date", how="inner", validate="many_to_one")
    cells = usable.groupby(["date", "target_id", "horizon_month_21d", "volatility_state_tminus1"], observed=True).agg(
        institutions=("company", "nunique"),
        forecast_log_sd_lag1=("forecast_log_lag1", lambda values: values.std(ddof=1)),
    ).reset_index()
    cells["forecast_disagreement_bp"] = config["bp_per_log_unit"] * cells["forecast_log_sd_lag1"]
    cells["quarter"] = cells["date"].dt.to_period("Q").astype(str)
    if cells["forecast_disagreement_bp"].isna().any() or (cells["institutions"] < 2).any():
        raise ValueError("A disagreement cell has missing dispersion or fewer than two institutions")
    quarterly = cells.groupby("quarter", observed=True).agg(
        forecast_disagreement_raw_bp=("forecast_disagreement_bp", "mean"),
        disagreement_cells=("forecast_disagreement_bp", "size"),
        fixing_dates=("date", "nunique"),
    ).reset_index()
    volatility_quarter = date_volatility.assign(
        quarter=date_volatility["date"].dt.to_period("Q").astype(str),
        volatility_bp=config["bp_per_log_unit"] * date_volatility[config["volatility_source"]],
    ).groupby("quarter", observed=True).agg(
        lagged_fx_volatility_20d_mean_bp=("volatility_bp", "mean"),
        volatility_dates=("date", "nunique"),
    ).reset_index()
    quarterly = quarterly.merge(volatility_quarter, on="quarter", how="left", validate="one_to_one")
    if len(quarterly) != 24:
        raise ValueError(f"Expected 24 quarterly disagreement estimates, found {len(quarterly)}")
    horizon = cells.groupby(["horizon_month_21d", "volatility_state_tminus1"], observed=True).agg(
        forecast_disagreement_raw_bp=("forecast_disagreement_bp", "mean"),
        disagreement_cells=("forecast_disagreement_bp", "size"),
        fixing_dates=("date", "nunique"),
        institutions_min=("institutions", "min"),
        institutions_max=("institutions", "max"),
    ).reset_index()
    expected = {(h, state) for h in range(1, 13) for state in STATES}
    observed = set(map(tuple, horizon[["horizon_month_21d", "volatility_state_tminus1"]].to_numpy()))
    if observed != expected:
        raise ValueError(f"Incomplete horizon/state disagreement grid: {sorted(expected - observed)}")
    return cells, quarterly, horizon, float(q25), float(q75)


def plot_quarterly(*, quarterly: pd.DataFrame, output: Path) -> float:
    x = np.arange(len(quarterly))
    fig, ax = plt.subplots(figsize=(12, 7.25), dpi=180)
    vol_ax = ax.twinx()
    outcome = ax.plot(x, quarterly["forecast_disagreement_fe_bp"], color="#20252B", lw=2.0, ls="--", marker="s", ms=4.5, label="FE-adjusted forecast disagreement")[0]
    volatility = vol_ax.plot(x, quarterly["lagged_fx_volatility_20d_mean_bp"], color="#2D72A6", lw=2.3, marker="o", ms=4.5, label="Lagged 20-day FX volatility")[0]
    ticks = list(range(0, 24, 2))
    ax.set_xticks(ticks, quarterly["quarter"].iloc[ticks], rotation=45, ha="right")
    ax.set_xlabel("Decision quarter")
    ax.set_ylabel("FE-adjusted forecast disagreement (log bp)")
    vol_ax.set_ylabel("Lagged 20-day FX volatility (bp)", color="#2D72A6")
    vol_ax.tick_params(axis="y", colors="#2D72A6")
    ax.grid(axis="y", color="#D8DEE7", linewidth=0.8)
    ax.grid(axis="x", visible=False)
    ax.spines["top"].set_visible(False)
    vol_ax.spines["top"].set_visible(False)
    ax.legend([outcome, volatility], [outcome.get_label(), volatility.get_label()], frameon=False, loc="upper left")
    correlation = float(quarterly["forecast_disagreement_fe_bp"].corr(quarterly["lagged_fx_volatility_20d_mean_bp"]))
    ax.text(0.98, 0.94, f"Corr = {correlation:.2f} ({len(quarterly)} quarters)", transform=ax.transAxes, ha="right")
    fig.suptitle("Forecast Disagreement across Decision Quarters", x=0.075, y=0.965, ha="left", fontsize=20, fontweight="bold", color="#17365D")
    fig.text(0.075, 0.025, "Cell sample SD × 10,000 -> quarter + horizon FE. Equal cell weights; common pooled horizon mix.\n"
             "Black: adjusted quarter levels. Blue: unchanged unique-date lagged volatility. No institution/target FE.", fontsize=9.2, color="#596579")
    fig.subplots_adjust(left=0.10, right=0.88, bottom=0.28, top=0.84)
    for ext in ["png", "pdf"]:
        fig.savefig(output / f"forecast_disagreement_across_quarters_h252.{ext}", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return correlation


def plot_horizon(*, horizon: pd.DataFrame, output: Path) -> None:
    fig, ax = plt.subplots(figsize=(12, 7.25), dpi=180)
    for state in STATES:
        subset = horizon[horizon["volatility_state_tminus1"].eq(state)].sort_values("horizon_month_21d", ascending=False)
        stable = subset[subset["horizon_month_21d"].ge(2)]
        ax.plot(stable["horizon_month_21d"], stable["forecast_disagreement_fe_bp"], label={"low": "Low volatility (bottom 25%)", "mid": "Mid volatility (middle 50%)", "high": "High volatility (top 25%)"}[state], color=COLORS[state], marker=MARKERS[state], lw=2.2, ms=6)
        sparse = subset[subset["horizon_month_21d"].eq(1)]
        ax.scatter(sparse["horizon_month_21d"], sparse["forecast_disagreement_fe_bp"], facecolors="white", edgecolors=COLORS[state], marker=MARKERS[state], s=52, linewidths=1.7, zorder=4)
    ax.set_xlim(12.35, 0.65)
    ax.set_xticks(range(12, 0, -1))
    ax.set_xlabel("Monthly horizon to fixed target (21 fixing days per bin)")
    ax.set_ylabel("FE-adjusted forecast disagreement (log bp)")
    ax.grid(axis="y", color="#D8DEE7", linewidth=0.8)
    ax.grid(axis="x", visible=False)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper right")
    fig.suptitle("Forecast Disagreement by Horizon and FX Volatility State", x=0.075, y=0.965, ha="left", fontsize=20, fontweight="bold", color="#17365D")
    fig.text(0.075, 0.025, "Cross-sectional sample SD of inherited log forecasts within each date × target cell, multiplied by 10,000.\n"
             "Quarter FE + horizon-state effects; common pooled quarter mix. No institution/target FE.\n"
             "Equal cell weights. No second square root or clipping. Hollow one-month points remain sparse.", fontsize=9.2, color="#596579")
    fig.subplots_adjust(left=0.10, right=0.97, top=0.82, bottom=0.22)
    for ext in ["png", "pdf"]:
        fig.savefig(output / f"forecast_disagreement_by_horizon_volatility_h252.{ext}", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def update_manifest(paths: list[tuple[Path, str]]) -> None:
    rows = [{"path": str(path.relative_to(ROOT)), "sha256": sha256_file(path), "role": role} for path, role in paths]
    pd.DataFrame(rows).sort_values("path").to_csv(BASE / "SOURCE_MANIFEST.csv", index=False)



def actual_codebook(*, table: pd.DataFrame, name: str, output: Path) -> None:
    meanings={
        'date':'Observation/decision fixing date; not target date', 'target_id':'Upstream forecast target identifier',
        'quarter':'Calendar quarter of the observation date', 'horizon_month_21d':'ceil(remaining fixing days / 21), not calendar months',
        'volatility_state_tminus1':'low <= unique-date q25; high > q75; mid otherwise',
        'institutions':'Number of institutions within date × target cell',
        'forecast_log_sd_lag1':'Sample SD (N-1 denominator) of inherited log forecasts within a date × target cell',
        'forecast_disagreement_bp':'Raw cell inherited-forecast sample SD ×10,000; input to the adjustment',
        'forecast_disagreement_raw_bp':'Unadjusted equal-cell mean retained for audit; not the displayed curve',
        'forecast_disagreement_fe_bp':'Displayed adjusted level at common pooled control mix; linear bp scale, no second sqrt',
        'disagreement_cells':'Number of equally weighted raw date × target cells in this displayed category',
        'fixing_dates':'Unique observation dates in this category',
        'lagged_fx_volatility_20d_mean_bp':'Unchanged quarter unique-date mean of lagged 20-day market-return SD ×10,000',
        'horizon_state':'Joint horizon-bin × volatility-state display key',
        'volatility_dates':'Unique dates contributing to quarterly volatility',
        'institutions_min':'Minimum institutions among raw cells in category',
        'institutions_max':'Maximum institutions among raw cells in category',
        'fitted_disagreement_bp':'Fitted raw-cell SD level from the indicated FE model',
        'residual_disagreement_bp':'Raw cell SD minus fitted model level; not used as the curve',
    }
    rows=[]
    for name_col in table:
        x=table[name_col];item={'table':name,'variable':name_col,'definition':meanings.get(name_col,'Model/category identity or support field; see specification'),
          'dtype':str(x.dtype),'rows':len(x),'missing':int(x.isna().sum()),'unique':int(x.nunique()),
          'unit':'log bp' if name_col.endswith('_bp') else 'log units' if name_col=='forecast_log_sd_lag1' else 'identifier/count'}
        if pd.api.types.is_numeric_dtype(x):item.update(mean=float(x.mean()),sd=float(x.std()),min=float(x.min()),max=float(x.max()))
        rows.append(item)
    pd.DataFrame(rows).to_csv(output/f'{name}_codebook.csv',index=False)


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,default=CONFIG_PATH)
    args=parser.parse_args();config_path=args.config.resolve();config=load_config(path=config_path)
    panel,input_hash,metadata_hash=load_panel(config)
    cells,quarterly,horizon,q25,q75=build_cells(panel,config)
    if cells.duplicated(['date','target_id']).any():raise ValueError('Nonunique date × target cell')
    cells['horizon_state']=cells.horizon_month_21d.astype(str).str.zfill(2)+'|'+cells.volatility_state_tminus1
    history=ROOT/config['history_snapshot']/BASE.relative_to(ROOT)/'output'
    saved=pd.read_csv(history/'forecast_disagreement_cells_h252.csv',parse_dates=['date'])
    keys=['date','target_id'];raw_compare=cells.merge(saved,on=keys,validate='one_to_one',suffixes=('','_before'))
    raw_difference=float(np.max(np.abs(raw_compare.forecast_disagreement_bp-raw_compare.forecast_disagreement_bp_before)))
    if len(raw_compare)!=len(cells) or len(cells)!=len(saved) or raw_difference>config['validation_tolerance']:raise ValueError('Raw cell sample or definition changed')
    OUTPUT.mkdir(parents=True,exist_ok=True);models={};fit_tables={};canonical=[]
    for name in ['quarterly','horizon_state']:
        settings=config['models'][name]
        adjusted,coefficients,fitted,weights,diagnostics=standardize(cells=cells,outcome='forecast_disagreement_bp',display=settings['display'],controls=settings['controls'],tolerance=config['validation_tolerance'])
        models[name]={**settings,**diagnostics}
        for kind,table in [('coefficients',coefficients),('model_cells',fitted),('standardization_weights',weights)]:
            path=OUTPUT/f'forecast_disagreement_{name}_{kind}_h252.csv';table.to_csv(path,index=False,date_format='%Y-%m-%d');canonical.append((path,'model_result'))
        fit_tables[name]=fitted
        if name=='quarterly':quarterly=quarterly.merge(adjusted,on='quarter',validate='one_to_one')
        else:
            adjusted[['horizon_month_21d','volatility_state_tminus1']]=adjusted.horizon_state.str.split('|',expand=True)
            adjusted['horizon_month_21d']=adjusted.horizon_month_21d.astype(int)
            horizon=horizon.merge(adjusted,on=['horizon_month_21d','volatility_state_tminus1'],validate='one_to_one')
    if len(quarterly)!=24 or len(horizon)!=36 or quarterly.forecast_disagreement_fe_bp.isna().any() or horizon.forecast_disagreement_fe_bp.isna().any():raise ValueError('Incomplete adjusted display grid')
    cells.to_csv(OUTPUT/'forecast_disagreement_cells_h252.csv',index=False,date_format='%Y-%m-%d')
    quarterly.to_csv(OUTPUT/'forecast_disagreement_across_quarters_h252.csv',index=False)
    horizon.to_csv(OUTPUT/'forecast_disagreement_by_horizon_volatility_h252.csv',index=False)
    support=cells.groupby(['quarter','horizon_month_21d','volatility_state_tminus1']).size().rename('disagreement_cells').reindex(pd.MultiIndex.from_product([sorted(cells.quarter.unique()),range(1,13),STATES],names=['quarter','horizon_month_21d','volatility_state_tminus1']),fill_value=0).reset_index()
    support.to_csv(OUTPUT/'forecast_disagreement_support_h252.csv',index=False)
    for name,table in [('forecast_disagreement_cells',cells),('forecast_disagreement_quarters',quarterly),('forecast_disagreement_horizon_state',horizon)]:actual_codebook(table=table,name=name,output=OUTPUT)
    correlation=plot_quarterly(quarterly=quarterly,output=OUTPUT);plot_horizon(horizon=horizon,output=OUTPUT)
    previous_quarter=pd.read_csv(history/'forecast_disagreement_across_quarters_h252.csv')
    qc=quarterly.merge(previous_quarter,on='quarter',validate='one_to_one',suffixes=('','_before'))
    raw_quarter_difference=float(np.max(np.abs(qc.forecast_disagreement_raw_bp-qc.forecast_disagreement_raw_bp_before)))
    volatility_difference=float(np.max(np.abs(qc.lagged_fx_volatility_20d_mean_bp-qc.lagged_fx_volatility_20d_mean_bp_before)))
    if max(raw_quarter_difference,volatility_difference)>config['validation_tolerance']:raise ValueError('Raw quarter or volatility changed')
    if sha256_file(ROOT/config['input_panel'])!=input_hash or sha256_file(ROOT/config['input_metadata'])!=metadata_hash:raise ValueError('Input changed during build')
    protection=audit_protected_assets(root=ROOT,audit_dir=OUTPUT/'fe_change_audit')
    validation={'cell_keys_unique':True,'all_cells_two_or_more_institutions':bool(cells.institutions.ge(2).all()),'raw_cell_max_change_bp':raw_difference,
      'raw_quarter_max_change_bp':raw_quarter_difference,'quarter_volatility_max_change_bp':volatility_difference,'same_cell_sample_before_after':True,
      'all_24_quarters_and_36_horizon_state_nodes':True,'no_institution_or_target_fe':True,'no_second_sqrt_or_clipping':True,
      **protection,'input_panel_and_metadata_unchanged':True}
    metadata={'spec_id':config['spec_id'],'generated_at_utc':datetime.now(timezone.utc).isoformat(),'command':sys.argv,'effective_config':config,
      'python_version':sys.version,'python_executable':sys.executable,'platform':platform.platform(),
      'packages':{'numpy':np.__version__,'pandas':pd.__version__,'matplotlib':matplotlib.__version__},
      'input':{'panel':config['input_panel'],'panel_sha256':input_hash,'consensus_metadata':config['input_metadata'],'consensus_metadata_sha256':metadata_hash},
      'sample':{'rows_with_inherited_forecast':len(panel),'rows_used_with_volatility':int(cells.institutions.sum()),'date_target_cells':len(cells),
        'institutions':int(panel.company.nunique()),'targets':int(panel.target_id.nunique()),'dates':int(cells.date.nunique()),
        'date_min':str(cells.date.min().date()),'date_max':str(cells.date.max().date())},
      'dispersion':{'definition':config['dispersion_definition'],'aggregation':config['aggregation'],'fixed_effects':config['fixed_effects'],
        'quarter_correlation_with_volatility':correlation,'raw_quarter_correlation_with_volatility':float(quarterly.forecast_disagreement_raw_bp.corr(quarterly.lagged_fx_volatility_20d_mean_bp))},
      'models':models,'volatility_state':{'source':config['volatility_source'],'q25':q25,'q75':q75,'usable_dates':int(cells.date.nunique())},
      'quarterly':{'quarters':len(quarterly),'cells':int(quarterly.disagreement_cells.sum())},
      'horizon_state':{'nodes':len(horizon),'horizon_one_cell_counts':horizon.loc[horizon.horizon_month_21d.eq(1),['volatility_state_tminus1','disagreement_cells']].to_dict('records')},
      'validation':validation,'code_sha256':sha256_file(Path(__file__)),'shared_fe_code_sha256':sha256_file(BASE/'code/fe_standardization.py'),
      'config_sha256':sha256_file(config_path),'specification_sha256':sha256_file(BASE/'docs/build_forecast_disagreement.md'),
      'protection_audit_code_sha256':sha256_file(BASE/'code/protection_audit.py'),
      'history_snapshot':config['history_snapshot'],'randomness':'none','environment_lock':'No resolved project lock; existing runtime used without installing packages',
      'version_control':'Project Git root not present; execution source identity recorded as SHA-256',
      'limitations':['Descriptive adjusted levels; not a causal volatility model','Sparse or absent quarter × horizon × state cells require the specified additive quarter effect; support table is saved','Institution composition changes are not controlled by an institution FE','Inherited forecast timing and existing input-source limitations retained'],
      'visual_qa':'pending'}
    generated=[p for p in OUTPUT.glob('*') if p.is_file() and p.suffix in ['.csv','.png','.pdf']]
    metadata['output_sha256']={str(p.relative_to(BASE)):sha256_file(p) for p in generated}
    path=OUTPUT/'forecast_disagreement_metadata.json';path.write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n')
    paths=[(config_path,'config'),(Path(__file__),'code'),(BASE/'code/fe_standardization.py','code'),(BASE/'README.md','docs'),(BASE/'docs/build_forecast_disagreement.md','docs'),
      (ROOT/config['input_panel'],'input'),(ROOT/config['input_metadata'],'input'),(path,'run_metadata')]+[(p,'generated_result') for p in generated]
    update_manifest(paths)
    print(json.dumps({'sample':metadata['sample'],'correlation':correlation,'models':models,'validation':validation},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
