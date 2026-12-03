"""Build the fixed-horizon figure; economic/graphical definitions: ../docs/specification.md."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import platform
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np
import pandas as pd

BASE=Path(__file__).resolve().parents[1]
ROOT=BASE.parents[2]
OUT=BASE/'output'
STEM='fixed_horizon_forecasts_vs_realizations'
KEY=['date','company','target_id']


def digest(path: Path) -> str:
    with path.open('rb') as handle:return hashlib.file_digest(handle,'sha256').hexdigest()


def save_json(*, path: Path, value: dict) -> None:
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def check_protection() -> int:
    records=json.loads((OUT/'audit/protection_before.json').read_text())['protected_assets']
    for name,expected in records.items():
        if digest(ROOT/name)!=expected:raise ValueError(f'Protected parent asset changed: {name}')
    return len(records)


def load_helper(*, path: Path):
    spec=importlib.util.spec_from_file_location('original_presentation_helpers',path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.horizontal_swarm


def prepare(*, config: dict, sources: dict) -> tuple[pd.DataFrame,pd.DataFrame]:
    cols=KEY+['target_fixing_date','target_fixing_day_index','fixing_day_index','horizon_fixing_days','forecast_level','forecast_log','risk_set_observed','central_parity_usdcny']
    panel=pd.read_csv(sources['input_panel'],usecols=cols)
    if panel.duplicated(KEY).any():raise ValueError('Duplicate source institution/date/target')
    fixing=panel[['date','fixing_day_index','central_parity_usdcny']].drop_duplicates().sort_values('fixing_day_index')
    if fixing.date.duplicated().any() or fixing.fixing_day_index.duplicated().any():raise ValueError('Conflicting source fixing calendar')
    if not np.array_equal(np.diff(fixing.fixing_day_index),np.ones(len(fixing)-1)):raise ValueError('Noncontinuous fixing calendar')
    if not np.allclose(panel.target_fixing_day_index-panel.fixing_day_index,panel.horizon_fixing_days):raise ValueError('Horizon timing mismatch')
    selected=panel.loc[panel.horizon_fixing_days.eq(config['horizon_fixing_days']) & panel.risk_set_observed.eq(True) & np.isfinite(panel.forecast_log)].copy()
    if not np.allclose(np.log(selected.forecast_level),selected.forecast_log,rtol=0,atol=1e-13):raise ValueError('Forecast level/log mismatch')
    realized=fixing[['date','central_parity_usdcny']].rename(columns={'date':'target_fixing_date','central_parity_usdcny':'realized_fixing_usdcny'})
    selected=selected.merge(realized,on='target_fixing_date',how='left',validate='many_to_one')
    selected=selected.loc[selected.realized_fixing_usdcny.notna()].copy()
    selected=selected.loc[selected.groupby('target_id').company.transform('nunique').ge(config['minimum_institutions'])].copy()
    observations=selected[KEY+['target_fixing_date','horizon_fixing_days','forecast_level','forecast_log','realized_fixing_usdcny']].sort_values(['target_id','forecast_level','company']).reset_index(drop=True)
    if observations.empty:raise ValueError('No eligible targets')
    swarm=load_helper(path=sources['shared_presentation_code'])
    observations['plot_offset']=np.nan
    summaries=[]
    for target,g in observations.groupby('target_id',sort=True):
        if g.date.nunique()!=1 or g.target_fixing_date.nunique()!=1 or g.realized_fixing_usdcny.nunique()!=1:raise ValueError('Inconsistent target cell')
        levels=g.forecast_level.to_numpy()
        q1,median,q3=np.quantile(levels,config['box_quantiles'],method=config['quantile_method'])
        iqr=q3-q1
        lower=levels[levels>=q1-config['whisker_iqr_multiplier']*iqr].min()
        upper=levels[levels<=q3+config['whisker_iqr_multiplier']*iqr].max()
        xy=swarm(levels=levels,horizontal_step=config['figure']['stack_horizontal_step'],vertical_gap=config['figure']['stack_vertical_gap'])
        if np.max(np.abs(xy[:,0]))>=.40:raise ValueError('Stacked points exceed target-cell width')
        observations.loc[g.index,'plot_offset']=xy[:,0]
        actual=float(g.realized_fixing_usdcny.iloc[0])
        summaries.append({'target_id':target,'observation_date':g.date.iloc[0],'target_fixing_date':g.target_fixing_date.iloc[0],'horizon_fixing_days':config['horizon_fixing_days'],'institutions':len(g),'distinct_forecasts':g.forecast_level.nunique(),'forecast_min':float(levels.min()),'forecast_q25':float(q1),'forecast_median':float(median),'forecast_q75':float(q3),'forecast_max':float(levels.max()),'whisker_low':float(lower),'whisker_high':float(upper),'realized_fixing_usdcny':actual,'median_minus_realization':float(median-actual),'share_above_realization':float(np.mean(levels>actual)),'outlier_count':int(((levels<lower)|(levels>upper)).sum())})
    summary=pd.DataFrame(summaries)
    prior=pd.read_csv(sources['prior_support_csv'])
    prior=prior.loc[prior.usable].set_index('target_id')
    indexed=summary.set_index('target_id')
    if set(indexed.index)!=set(prior.index):raise ValueError('Target coverage differs from prior support check')
    for field in ['institutions','observation_date','target_fixing_date']:
        if not indexed[field].equals(prior.loc[indexed.index,field]):raise ValueError(f'Prior support changed: {field}')
    if not np.allclose(indexed.realized_fixing_usdcny,prior.loc[indexed.index,'realized_fixing_usdcny'],rtol=0,atol=1e-12):raise ValueError('Realization mismatch against prior audit')
    return observations,summary


def draw(*, observations: pd.DataFrame, summary: pd.DataFrame, config: dict) -> dict:
    f=config['figure'];c=config['colors'];per_row=f['targets_per_row'];rows=int(np.ceil(len(summary)/per_row))
    plt.rcParams.update({'font.family':'DejaVu Sans','pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
    fig,axes=plt.subplots(rows,1,figsize=f['size_inches'],sharey=True,squeeze=False)
    fig.subplots_adjust(left=.067,right=.98,bottom=.12,top=.80,hspace=.38)
    fig.text(.067,.952,'Forecast distributions and realized exchange rates',fontsize=25,color=c['text'],weight='normal')
    fig.text(.067,.910,f"Each forecast observed exactly {config['horizon_fixing_days']} fixing days before its target | {len(summary)} targets | {len(observations):,} institution forecasts",fontsize=14,color=c['muted'])
    legend=[Patch(facecolor=c['box_fill'],edgecolor=c['forecasts'],label='Middle 50% of forecasts'),Line2D([],[],color=c['median'],lw=2.2,label='Forecast median'),Line2D([],[],marker='o',lw=0,color=c['forecasts'],alpha=.55,ms=4,label='Individual institution'),Line2D([],[],color=c['realization'],lw=3,label='Realized target fixing')]
    fig.legend(handles=legend,loc='upper left',bbox_to_anchor=(.064,.875),ncol=4,frameon=False,fontsize=12,columnspacing=2.0)
    ymin=min(observations.forecast_level.min(),summary.realized_fixing_usdcny.min())-f['vertical_padding']
    ymax=max(observations.forecast_level.max(),summary.realized_fixing_usdcny.max())+f['vertical_padding']
    plotted=0
    for row,ax in enumerate(axes[:,0]):
        sub=summary.iloc[row*per_row:(row+1)*per_row]
        for pos,s in enumerate(sub.itertuples()):
            points=observations.loc[observations.target_id.eq(s.target_id)]
            stats=[{'q1':s.forecast_q25,'med':s.forecast_median,'q3':s.forecast_q75,'whislo':s.whisker_low,'whishi':s.whisker_high,'fliers':[]}]
            ax.bxp(stats,positions=[pos],widths=f['box_width'],showfliers=False,patch_artist=True,manage_ticks=False,boxprops={'facecolor':c['box_fill'],'edgecolor':c['forecasts'],'linewidth':1.1,'alpha':.75},medianprops={'color':c['median'],'linewidth':2.1},whiskerprops={'color':c['forecasts'],'linewidth':1.1},capprops={'color':c['forecasts'],'linewidth':1.1})
            ax.scatter(pos+points.plot_offset,points.forecast_level,s=f['point_size'],color=c['forecasts'],alpha=f['point_alpha'],linewidths=0,zorder=3)
            plotted+=len(points)
            ax.hlines(s.realized_fixing_usdcny,pos-f['realization_width']/2,pos+f['realization_width']/2,color=c['realization'],lw=2.6,zorder=6)
        ax.set_ylim(ymin,ymax);ax.set_xlim(-.65,per_row-.35)
        ax.set_ylabel('USD/CNY (RMB per USD)',fontsize=12,color=c['text'])
        ax.set_xticks(np.arange(len(sub)),[f'{s.target_id}\nn = {s.institutions}' for s in sub.itertuples()],fontsize=10.5)
        ax.tick_params(axis='x',length=0,pad=10);ax.tick_params(axis='y',labelsize=11)
        ax.grid(axis='y',color=c['grid'],lw=.8);ax.set_axisbelow(True)
        ax.spines['left'].set_color('#B8C2CA');ax.spines['bottom'].set_color('#B8C2CA')
    fig.text(.067,.048,'Target dates are shown below each group; n is the number of institutions. All forecasts, including outliers, are retained.',fontsize=11,color=c['muted'])
    fig.text(.067,.023,'Both rows use the same vertical scale. Whiskers follow the 1.5 x interquartile-range rule; realizations use the mapped target fixing date.',fontsize=10.5,color=c['muted'])
    fig.savefig(BASE/f'{STEM}.png',dpi=f['png_dpi'],facecolor='white')
    fig.savefig(OUT/'preview.png',dpi=f['preview_dpi'],facecolor='white')
    fig.savefig(OUT/'pdf'/f'{STEM}.pdf',facecolor='white')
    plt.close(fig)
    return {'plotted_institution_points':plotted,'realization_segments':len(summary),'rows':rows,'shared_y_limits':[float(ymin),float(ymax)]}


DEFINITIONS={
'date':('Forecast observation date, not last revision date','date'),'company':('Source institution identifier','identifier'),'target_id':('Nominal forecast target date','date'),'observation_date':('Exact-horizon snapshot date for this target','date'),'target_fixing_date':('Source-mapped fixing date for the target realization','date'),'horizon_fixing_days':('Target fixing index minus observation fixing index','fixing days'),'forecast_level':('Current institution forecast in source exchange-rate levels','RMB/USD'),'forecast_log':('Natural logarithm of current forecast level','log RMB/USD'),'realized_fixing_usdcny':('Active-panel fixing on target_fixing_date','RMB/USD'),'plot_offset':('Deterministic horizontal point offset; no economic meaning','plot coordinate'),'institutions':('Distinct institutions observed for target at exact horizon','count'),'distinct_forecasts':('Distinct numeric forecast levels in target cell','count'),'forecast_min':('Smallest forecast; no outlier exclusion','RMB/USD'),'forecast_q25':('25th percentile of forecast levels, linear interpolation','RMB/USD'),'forecast_median':('50th percentile of forecast levels','RMB/USD'),'forecast_q75':('75th percentile of forecast levels, linear interpolation','RMB/USD'),'forecast_max':('Largest forecast; no outlier exclusion','RMB/USD'),'whisker_low':('Smallest observation within 1.5 IQR of lower box edge','RMB/USD'),'whisker_high':('Largest observation within 1.5 IQR of upper box edge','RMB/USD'),'median_minus_realization':('Forecast median minus realized fixing','RMB/USD'),'share_above_realization':('Fraction of individual forecasts strictly above realization','fraction'),'outlier_count':('Observations outside whiskers; all retained in scatter','count')}


def codebook(*, tables: dict) -> pd.DataFrame:
    rows=[]
    for name,table in tables.items():
        for field,series in table.items():
            definition,unit=DEFINITIONS[field]
            numeric=pd.api.types.is_numeric_dtype(series)
            rows.append({'table':name,'field':field,'definition':definition,'unit':unit,'dtype':str(series.dtype),'rows':len(table),'missing':int(series.isna().sum()),'unique':int(series.nunique()),'mean':float(series.mean()) if numeric else None,'std':float(series.std()) if numeric else None,'min':float(series.min()) if numeric else None,'max':float(series.max()) if numeric else None})
    return pd.DataFrame(rows)


def documents() -> None:
    r=json.loads((OUT/'results.json').read_text());s=pd.read_csv(OUT/'target_summary.csv')
    lines=['# Fixed-horizon forecast distributions vs realizations','',f"The figure covers {r['targets']} targets from {r['first_target']} to {r['last_target']}. Each target is observed exactly {r['horizon_fixing_days']} fixing days in advance, with {r['min_institutions']}-{r['max_institutions']} institutions per target (median {r['median_institutions']:g}). All {r['observations']:,} institution forecasts are plotted.",'',f'![Fixed-horizon forecast distributions]({STEM}.png)','', 'Blue boxes cover the middle 50% of forecasts; the dark line is the median. Faint dots show every institution, including observations outside the whiskers. Red short lines show realized target fixings. Horizontal point stacking only avoids overlap. Both rows share a vertical scale.','', 'A compact box can lie far from the red realization: agreement across institutions can coexist with shared forecast error. The figure is descriptive; it does not test correlation, causality or independent sample size. The median differs from the geometric-mean center in the earlier three-case figure.','', '## Coverage','', 'Every target meeting the specified timing, forecast and realization conditions is included. No trimming, same-day revision or volatility filter is imposed. Targets outside the active realization window are excluded. Nominal quarter-end labels can differ from actual fixing dates. See output/target_summary.csv for the exact date mapping.','', '## Target counts','', '| Target | Observation date | Actual fixing date | Institutions |','|---|---|---|---:|']
    lines += [f'| {v.target_id} | {v.observation_date} | {v.target_fixing_date} | {v.institutions} |' for v in s.itertuples()]
    lines += ['', '## Rebuild','', 'From this module, run:','', '```sh','/usr/local/bin/python3.13 -B code/build_figure.py --config config/figure.json','/usr/local/bin/python3.13 -B code/verify_figure.py','```','', 'Inputs are protected processed active-project panels, not an upstream reconstruction. Actual settings, input/code hashes, environment and figure hashes are in output/run_metadata.json. Independent numeric checks and actual visual review are recorded separately. No root Git repository or resolved environment lock is available.','']
    (BASE/'README.md').write_text('\n'.join(lines))
    (BASE/'docs/handoff.md').write_text(f"# Fixed-horizon plotting handoff\n\nNumerical build completed for {r['targets']} targets and {r['observations']:,} forecasts at {r['horizon_fixing_days']} fixing days. PNG, vector PDF, plotting tables and actual-data codebook were generated.\n\nAuthority: output/results.json, output/forecast_observations.csv and output/target_summary.csv. Definitions/settings: docs/specification.md and config/figure.json.\n\nExisting parent scientific assets are protected by output/audit/protection_before.json. No upstream estimation or source changes were performed. Numerical verification is recorded in output/independent_validation.json; visual status is in output/visual_review.json and resets to pending on rebuild.\n")


def main() -> None:
    parser=argparse.ArgumentParser();parser.add_argument('--config',type=Path,default=Path('config/figure.json'));args=parser.parse_args()
    config_path=args.config if args.config.is_absolute() else BASE/args.config
    config=json.loads(config_path.read_text())
    if not (config['require_risk_set_observed'] and config['forecast_basis']=='current' and config['require_observed_realization']):raise ValueError('Unsupported sample settings')
    sources={k:ROOT/config[k] for k in ['input_panel','input_canonical_fact','input_canonical_metadata','prior_support_csv','prior_support_metadata','shared_presentation_code']}
    hashes={k:digest(p) for k,p in sources.items()}
    canonical=json.loads(sources['input_canonical_metadata'].read_text())
    if hashes['input_panel']!=canonical['input']['sha256']:raise ValueError('Canonical snapshot source identity mismatch')
    prior=json.loads(sources['prior_support_metadata'].read_text())
    if config['horizon_fixing_days']!=prior['effective_parameters']['horizon_fixing_days'] or hashes['prior_support_csv']!=prior['output']['sha256']:raise ValueError('Prior support identity or horizon mismatch')
    protected=check_protection()
    save_json(path=OUT/'visual_review.json',value={'status':'pending','reason':'Fresh build requires PNG and PDF inspection'})
    save_json(path=OUT/'independent_validation.json',value={'status':'pending','reason':'Fresh build requires independent verification'})
    obs,summary=prepare(config=config,sources=sources)
    obs.to_csv(OUT/'forecast_observations.csv',index=False);summary.to_csv(OUT/'target_summary.csv',index=False)
    tables={'forecast_observations':obs,'target_summary':summary}
    codebook(tables=tables).to_csv(OUT/'codebook.csv',index=False)
    rendering=draw(observations=pd.read_csv(OUT/'forecast_observations.csv'),summary=pd.read_csv(OUT/'target_summary.csv'),config=config)
    result={'spec_id':config['spec_id'],'horizon_fixing_days':config['horizon_fixing_days'],'targets':len(summary),'observations':len(obs),'distinct_institutions':int(obs.company.nunique()),'min_institutions':int(summary.institutions.min()),'median_institutions':float(summary.institutions.median()),'max_institutions':int(summary.institutions.max()),'first_target':summary.target_id.min(),'last_target':summary.target_id.max(),'png':f'{STEM}.png','pdf':f'output/pdf/{STEM}.pdf','rendering':rendering}
    save_json(path=OUT/'results.json',value=result);documents()
    if hashes!={k:digest(p) for k,p in sources.items()}:raise ValueError('Input changed during build')
    check_protection()
    outputs=['output/forecast_observations.csv','output/target_summary.csv','output/codebook.csv','output/results.json',f'{STEM}.png',f'output/pdf/{STEM}.pdf','output/preview.png','README.md','docs/handoff.md']
    code_paths=list((BASE/'code').glob('*.py'))+[config_path,BASE/'docs/specification.md',BASE/'AGENTS.md']
    metadata={'created_at_utc':datetime.now(timezone.utc).isoformat(),'effective_config':config,'inputs':{k:{'path':str(p.relative_to(ROOT)),'sha256':hashes[k]} for k,p in sources.items()},'code_and_settings_sha256':{str(p.relative_to(BASE)):digest(p) for p in code_paths},'runtime':{'python':sys.version,'executable':sys.executable,'pandas':pd.__version__,'numpy':np.__version__,'matplotlib':matplotlib.__version__,'platform':platform.platform(),'resolved_environment_lock':None,'root_git_repository':False},'execution_argv':sys.argv,'output_sha256':{name:digest(BASE/name) for name in outputs},'validation':{'keys_and_exact_horizon_checked':True,'source_fixing_calendar_checked':True,'prior_support_reconciled':True,'protected_parent_assets_unchanged':protected,'independent_verification':'pending in separate record','visual_review':'pending in separate record'},'upstream_reestimated':False}
    save_json(path=OUT/'run_metadata.json',value=metadata)
    manifest=[{'path':str(p.relative_to(BASE)),'sha256':digest(p)} for p in sorted(BASE.rglob('*')) if p.is_file() and p.name!='SOURCE_MANIFEST.csv' and '__pycache__' not in p.parts]
    pd.DataFrame(manifest).to_csv(BASE/'SOURCE_MANIFEST.csv',index=False)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
