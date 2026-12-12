"""Generate two English figures from protected saved results; see ../docs/specification.md."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[1]
OUTPUT = BASE / 'output'


def digest(path: Path) -> str:
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def save_json(*, path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def source_files(*, config: dict) -> dict[str, Path]:
    rep = ROOT/config['source_module_root']
    diagnostic = rep/'Forecast Disagreement/Accuracy Volatility Diagnostics/output'
    return {
        'quarter_disagreement': rep/'Forecast Disagreement/output/forecast_disagreement_across_quarters_h252.csv',
        'quarter_accuracy': rep/'Forecast Accuracy/output/forecast_accuracy_across_quarters_h252.csv',
        'disagreement_metadata': rep/'Forecast Disagreement/output/forecast_disagreement_metadata.json',
        'accuracy_metadata': rep/'Forecast Accuracy/output/forecast_accuracy_metadata.json',
        'accuracy_manifest': rep/'Forecast Accuracy/SOURCE_MANIFEST.csv',
        'diagnostic_report_metadata': diagnostic/'report_metadata.json',
        'common_cells': diagnostic/'common_cells.csv',
        'common_observations': diagnostic/'common_observations.csv.gz',
    }


def check_sources(*, files: dict[str, Path], hashes: dict[str, str]) -> None:
    disagreement = json.loads(files['disagreement_metadata'].read_text())
    if hashes['quarter_disagreement'] != disagreement['output_sha256']['output/forecast_disagreement_across_quarters_h252.csv']:
        raise ValueError('Current Disagreement result identity mismatch')
    manifest = pd.read_csv(files['accuracy_manifest'])
    match = manifest.loc[manifest.path.str.endswith('/forecast_accuracy_across_quarters_h252.csv')]
    if len(match) != 1 or match.sha256.iloc[0] != hashes['quarter_accuracy']:
        raise ValueError('Current Accuracy result identity mismatch')
    report = json.loads(files['diagnostic_report_metadata'].read_text())
    for name in ['common_cells','common_observations']:
        if hashes[name] != report['canonical_results_sha256'][files[name].name]:
            raise ValueError(f'Raw diagnostic identity mismatch: {name}')
    if report['current_fe_metadata_sha256'] != hashes['disagreement_metadata']:
        raise ValueError('Diagnostic presentation context is stale')


def protection_check() -> int:
    saved = json.loads((OUTPUT/'audit/protection_before.json').read_text())['protected_scientific_assets']
    changed = [name for name, expected in saved.items() if digest(ROOT/name) != expected]
    if changed: raise ValueError(f'Pre-existing scientific assets changed: {changed}')
    return len(saved)


def quarterly_view(*, files: dict[str, Path]) -> pd.DataFrame:
    d = pd.read_csv(files['quarter_disagreement']);a = pd.read_csv(files['quarter_accuracy'])
    if d.quarter.duplicated().any() or a.quarter.duplicated().any() or set(d.quarter) != set(a.quarter):
        raise ValueError('Quarterly source keys do not match')
    table = d[['quarter','forecast_disagreement_fe_bp']].merge(a[['quarter','rmse_fe_bp']],on='quarter',validate='one_to_one').sort_values('quarter').reset_index(drop=True)
    if len(table) != 24 or table.isna().any().any(): raise ValueError('Expected 24 complete quarters')
    return table


def case_views(*, files: dict[str, Path], config: dict) -> tuple[pd.DataFrame,pd.DataFrame]:
    cases = config['cases']
    if len(cases) != 3 or len({x['target_id'] for x in cases}) != 3 or len({x['observation_date'] for x in cases}) != 1:
        raise ValueError('Three different targets at one observation date are required')
    source_cells = pd.read_csv(files['common_cells']);source_cells = source_cells.loc[source_cells.forecast_basis.eq('current')]
    observations = pd.read_csv(files['common_observations'])
    summaries = []; selections = []
    for item in cases:
        obs = observations.loc[observations.date.eq(item['observation_date']) & observations.target_id.eq(item['target_id'])].sort_values('company').copy()
        ref = source_cells.loc[source_cells.date.eq(item['observation_date']) & source_cells.target_id.eq(item['target_id'])]
        if len(ref) != 1 or len(obs) < config['minimum_institutions']: raise ValueError('Selected case missing or too small')
        if obs.duplicated(['date','company','target_id']).any() or len(obs) != int(ref.institutions.iloc[0]): raise ValueError('Case sample mismatch')
        if any(obs[field].nunique() != 1 for field in ['target_level_usdcny','central_parity_usdcny','target_fixing_date']): raise ValueError('Conflicting case realizations')
        log_forecasts = obs.forecast_log.to_numpy();levels = np.exp(log_forecasts)
        actual = float(obs.target_level_usdcny.iloc[0]);current = float(obs.central_parity_usdcny.iloc[0]);log_center = float(np.mean(log_forecasts));center = float(np.exp(log_center))
        errors = (np.log(actual)-log_forecasts)*10000
        sd = float(np.std(log_forecasts,ddof=1)*10000);variance = float(np.var(log_forecasts,ddof=0)*1e8);mse = float(np.mean(errors**2));common_error = float((np.log(actual)-log_center)*10000)
        tol = config['numeric_tolerance_bp']
        if max(abs(sd-ref.dispersion_bp.iloc[0]),abs(np.sqrt(mse)-ref.rmse_bp.iloc[0]),abs(common_error-ref.common_error_bp.iloc[0])) > tol:
            raise ValueError('Raw case measures differ from canonical saved cells')
        if abs(mse-variance-common_error**2) > tol*100: raise ValueError('Single-cell accounting identity failed')
        if np.max(abs(errors-obs.forecast_error_bp.to_numpy())) > tol: raise ValueError('Individual errors do not match source')
        p10,p90 = np.quantile(levels,config['central_interval_quantiles'])
        summaries.append({'case_id':item['case_id'],'date':item['observation_date'],'target_id':item['target_id'],
            'target_fixing_date':obs.target_fixing_date.iloc[0],'institutions':len(obs),'horizon_month_21d':int(ref.horizon_month_21d.iloc[0]),
            'forecast_center_usdcny':center,'actual_target_usdcny':actual,'observation_fixing_usdcny':current,
            'forecast_p10_usdcny':float(p10),'forecast_p90_usdcny':float(p90),'center_realization_gap_usdcny':float(center-actual),
            'disagreement_raw_bp':sd,'rmse_raw_bp':float(np.sqrt(mse)),'population_variance_bp2':variance,
            'common_error_bp':common_error,'common_squared_error_bp2':common_error**2,'mse_bp2':mse,
            'common_error_share':common_error**2/mse,'forecast_above_realization_share':float(np.mean(levels>actual))})
        obs.insert(0,'case_id',item['case_id']);obs['forecast_level_usdcny']=levels;selections.append(obs)
    summary = pd.DataFrame(summaries);points = pd.concat(selections,ignore_index=True)
    if points.duplicated(['date','company','target_id']).any() or not set(points.case_id).issubset(set(summary.case_id)): raise ValueError('Case key or foreign-key failure')
    if summary.observation_fixing_usdcny.nunique() != 1: raise ValueError('Same-day benchmark mismatch')
    return summary,points


def horizontal_swarm(*, levels: np.ndarray, horizontal_step: float, vertical_gap: float) -> np.ndarray:
    placed=[]
    for level in sorted(levels):
        options=[0.]
        for i in range(1,len(levels)+1): options.extend([i*horizontal_step,-i*horizontal_step])
        for offset in options:
            if all(abs(offset-x) >= horizontal_step*.99 or abs(level-y) >= vertical_gap for x,y in placed):
                placed.append((offset,level));break
    return np.asarray(placed)


def export_figure(*, figure, stem: str, config: dict) -> None:
    (OUTPUT/'pdf').mkdir(parents=True,exist_ok=True)
    figure.savefig(BASE/f'{stem}.png',dpi=config['png_dpi'],facecolor='white')
    figure.savefig(OUTPUT/'pdf'/f'{stem}.pdf',facecolor='white')
    plt.close(figure)


def draw_quarters(*, table: pd.DataFrame, config: dict) -> None:
    colors=config['colors'];x=np.arange(len(table));fig,ax=plt.subplots(figsize=config['figure_size_inches'])
    fig.subplots_adjust(left=.08,right=.975,bottom=.22,top=.79)
    fig.text(.08,.93,'Forecast disagreement and forecast accuracy',fontsize=27,color=colors['center'])
    fig.text(.08,.875,'Quarterly fixed-effect-adjusted series',fontsize=17,color=colors['muted'])
    ax.plot(x,table.forecast_disagreement_fe_bp,color=colors['forecasts'],lw=2.8,marker='o',ms=5.5,label='Forecast disagreement')
    ax.plot(x,table.rmse_fe_bp,color=colors['forecast_error'],lw=2.8,marker='o',ms=5.5,label='Forecast accuracy (RMSE)')
    ix=table.index[table.quarter.eq(config['highlight_quarter'])][0];ax.axvline(ix,color='#8995A0',ls=':',lw=1.5)
    for value,color,offset in [(table.forecast_disagreement_fe_bp.iloc[ix],colors['forecasts'],-27),(table.rmse_fe_bp.iloc[ix],colors['forecast_error'],18)]:
        ax.annotate(f'{config["highlight_quarter"]}: {value:.0f}',xy=(ix,value),xytext=(14,offset),textcoords='offset points',color=color,fontsize=17)
    ax.set_ylim(0,float(table[['forecast_disagreement_fe_bp','rmse_fe_bp']].max().max())*1.16);ax.set_xlim(-.5,23.5)
    ax.set_ylabel('FE-adjusted level (log bp)',fontsize=16);ax.set_xticks(x[::2],table.quarter.iloc[::2],rotation=40,ha='right');ax.tick_params(labelsize=14)
    ax.grid(axis='y',color='#E4E9ED');ax.set_axisbelow(True);ax.legend(loc='upper right',frameon=False,fontsize=17)
    fig.text(.08,.085,'Disagreement: quarter + horizon FE. Accuracy: institution + quarter + horizon FE.',fontsize=12,color=colors['muted'])
    fig.text(.08,.047,'Each series retains its own main sample and forecast timing. Higher RMSE means lower accuracy.',fontsize=12,color=colors['muted'])
    export_figure(figure=fig,stem='quarterly_disagreement_vs_accuracy',config=config)


def draw_cases(*, summary: pd.DataFrame, points: pd.DataFrame, config: dict) -> None:
    c=config['colors'];fig,ax=plt.subplots(figsize=config['figure_size_inches']);fig.subplots_adjust(left=.075,right=.96,bottom=.23,top=.76)
    fig.text(.075,.93,'Similar forecasts can share a large error',fontsize=27,color=c['center'])
    date=pd.Timestamp(summary.date.iloc[0]).strftime('%d %B %Y')
    fig.text(.075,.875,f'All forecasts observed on {date}; three different target dates',fontsize=17,color=c['muted'])
    positions=np.arange(3)*config['swarm']['case_spacing'];raw_y=[]
    for position,row in zip(positions,summary.itertuples()):
        levels=points.loc[points.case_id.eq(row.case_id),'forecast_level_usdcny'].to_numpy();raw_y.extend(levels);raw_y.append(row.actual_target_usdcny)
        xy=horizontal_swarm(levels=levels,horizontal_step=config['swarm']['horizontal_step'],vertical_gap=config['swarm']['vertical_minimum_gap'])
        if np.max(abs(xy[:,0])) >= config['swarm']['case_spacing']*.4: raise ValueError('Case clouds overlap horizontally')
        ax.scatter(position+xy[:,0],xy[:,1],s=45,color=c['forecasts'],alpha=.82,edgecolors='white',linewidths=.5,zorder=4)
        ax.vlines(position-.36,row.forecast_p10_usdcny,row.forecast_p90_usdcny,color=c['forecasts'],alpha=.40,lw=5,zorder=2)
        ax.hlines([row.forecast_p10_usdcny,row.forecast_p90_usdcny],position-.41,position-.31,color=c['forecasts'],lw=1.7)
        ax.scatter([position],[row.forecast_center_usdcny],marker='D',s=90,color=c['center'],edgecolors='white',linewidths=.9,zorder=5)
        ax.hlines(row.actual_target_usdcny,position-.26,position+.26,color=c['realization'],lw=2.8,zorder=3)
        gap_x=position+.43
        ax.vlines(gap_x,row.actual_target_usdcny,row.forecast_center_usdcny,color=c['forecast_error'],lw=2.2)
        ax.hlines([row.actual_target_usdcny,row.forecast_center_usdcny],gap_x-.045,gap_x+.045,color=c['forecast_error'],lw=2)
        ax.text(gap_x+.09,row.forecast_center_usdcny,f'{row.forecast_center_usdcny:.2f}',ha='left',va='center',color=c['center'],fontsize=17)
        ax.text(gap_x+.09,row.actual_target_usdcny,f'{row.actual_target_usdcny:.2f}',ha='left',va='center',color=c['realization'],fontsize=17)
    ax.set_ylim(min(raw_y)-.08,max(raw_y)+.12);ax.set_xlim(positions[0]-.65,positions[-1]+.88)
    ax.set_ylabel('USD/CNY (RMB per USD)',fontsize=16);ax.set_xticks(positions,[f'Target: {row.target_id}\n{row.institutions} institutions' for row in summary.itertuples()],fontsize=15)
    ax.tick_params(axis='y',labelsize=14);ax.tick_params(axis='x',length=0,pad=13);ax.grid(axis='y',color='#E5E9ED');ax.set_axisbelow(True)
    handles=[Line2D([],[],marker='o',lw=0,color=c['forecasts'],ms=6,label='Institution forecast'),Line2D([],[],marker='D',lw=0,color=c['center'],ms=7,label='Forecast center'),Line2D([],[],color=c['realization'],lw=2.8,label='Realized target fixing'),Line2D([],[],color=c['forecast_error'],lw=2.2,label='Center-to-realization gap')]
    fig.legend(handles=handles,loc='upper left',bbox_to_anchor=(.075,.832),ncol=4,frameon=False,fontsize=13,columnspacing=1.65,handletextpad=.65)
    fig.text(.075,.095,'Every available institution is shown. Blue side intervals cover the middle 80% of forecasts.',fontsize=12,color=c['muted'])
    fig.text(.075,.055,'Raw forecast levels; common vertical scale. Forecast centers are geometric means. Higher USD/CNY means a weaker RMB.',fontsize=12,color=c['muted'])
    export_figure(figure=fig,stem='three_target_cases',config=config)


def actual_codebook(*, tables: dict[str,pd.DataFrame]) -> pd.DataFrame:
    definitions={
        'quarter':('Observation quarter','calendar quarter'), 'case_id':('Configured illustration identifier','identifier'),
        'date':('Forecast observation date','date'), 'company':('Source institution identifier','identifier'),
        'target_id':('Nominal forecast target date','date'), 'target_fixing_date':('Actual fixing date used for target realization','date'),
        'institutions':('All available institutions in this selected cell','count'), 'horizon_month_21d':('Remaining horizon in 21-fixing-day groups','21 fixing days'),
        'forecast_disagreement_fe_bp':('Current main quarter/horizon-FE disagreement series','log bp'),
        'rmse_fe_bp':('Current main institution/quarter/horizon-FE Accuracy series; higher is less accurate','log bp'),
        'forecast_center_usdcny':('exp(mean of current log forecasts), a geometric mean','RMB/USD'),
        'actual_target_usdcny':('Realized target fixing inherited from the source diagnostic','RMB/USD'),
        'observation_fixing_usdcny':('Observation-day fixing inherited from the source diagnostic','RMB/USD'),
        'forecast_p10_usdcny':('10th percentile of all forecast levels','RMB/USD'), 'forecast_p90_usdcny':('90th percentile of all forecast levels','RMB/USD'),
        'center_realization_gap_usdcny':('Forecast center minus realized target fixing','RMB/USD'),
        'disagreement_raw_bp':('Sample SD of current log forecasts multiplied by 10000','log bp'),
        'rmse_raw_bp':('Square root of mean squared institution forecast errors','log bp'),
        'population_variance_bp2':('Within-cell population log-forecast variance times 100000000','log bp squared'),
        'common_error_bp':('Log realization minus mean log forecast, times 10000','log bp'),
        'common_squared_error_bp2':('Squared error of the mean log forecast','log bp squared'),
        'mse_bp2':('Mean squared institution error','log bp squared'),
        'common_error_share':('Squared error of the mean divided by total mean squared error','fraction'),
        'forecast_above_realization_share':('Share of individual forecast levels above the realization','fraction'),
        'forecast_level_usdcny':('exp(current forecast_log), generated presentation variable','RMB/USD'),
        'forecast_log':('Current log forecast retained from source','log RMB/USD'),
        'forecast_log_lag1':('Inherited prior log forecast retained from source; not plotted in case figure','log RMB/USD'),
        'target_level_usdcny':('Target realized fixing retained from source','RMB/USD'),
        'central_parity_usdcny':('Observation-day fixing retained from source','RMB/USD'),
        'forecast_error_bp':('Log realization minus individual current log forecast, times 10000','log bp'),
        'squared_error_bp2':('Squared individual forecast error retained from source','log bp squared'),
        'realized_future_change_bp':('Log target fixing minus observation fixing, times 10000','log bp'),
        'forecast_implied_change_bp':('Log forecast minus observation fixing, times 10000','log bp'),
        'volatility_observation_bp':('Source observation-day lagged 20-day market volatility','bp'),
    }
    rows=[]
    for name,table in tables.items():
        for field in table.columns:
            description,unit=definitions.get(field,('Retained source field; see source codebook','source unit'))
            s=table[field];numeric=pd.to_numeric(s,errors='coerce') if pd.api.types.is_numeric_dtype(s) else None
            rows.append({'table':name,'field':field,'definition':description,'unit':unit,'dtype':str(s.dtype),'rows':len(s),
                'missing':int(s.isna().sum()),'unique':int(s.nunique()),'mean':float(numeric.mean()) if numeric is not None else None,
                'min':float(numeric.min()) if numeric is not None else None,'max':float(numeric.max()) if numeric is not None else None})
    return pd.DataFrame(rows)


def write_documents(*, results: dict, config: dict) -> None:
    lines=['# Why forecast disagreement differs from forecast accuracy','',
        'Two English figures are ready for presentation. Figure 1 compares the current quarterly curves. Figure 2 shows how forecasts can cluster together while their center misses the realization.','',
        '## Figure 1: quarterly comparison','',
        '![Quarterly comparison](quarterly_disagreement_vs_accuracy.png)','',
        'The blue line is Forecast Disagreement. The orange line is Forecast Accuracy measured by root mean squared error (RMSE). Higher RMSE means lower accuracy. Both use log basis points: one log basis point is 0.0001 in natural-log exchange-rate units.','',
        f"In {results['highlight_quarter']}, adjusted disagreement is {results['highlight_disagreement_bp']:.0f} log bp, while adjusted RMSE is {results['highlight_rmse_bp']:.0f} log bp. This motivates the question: how can institutions disagree relatively little while forecast errors remain large?",'',
        'These are the existing main results. Disagreement retains quarter and horizon fixed effects (FE). Accuracy retains institution, quarter and horizon FE. Each retains its own main sample and forecast timing; this figure is a comparison of quarterly patterns, not a same-sample accounting decomposition.','',
        '## Figure 2: three real target dates','',
        '![Three target cases](three_target_cases.png)','',
        f"All forecasts were observed on {results['observation_date']}. Each horizontal group has a different target. All available institutions are shown, using a shared vertical USD/CNY axis. USD/CNY is RMB per USD; a larger value means a weaker RMB.",'',
        '| Target | Actual fixing date | Institutions | Forecast center | Realized fixing | Common share of squared error |',
        '|---|---|---:|---:|---:|---:|']
    for row in results['cases']:
        lines.append(f"| {row['target_id']} | {row['target_fixing_date']} | {row['institutions']} | {row['forecast_center_usdcny']:.4f} | {row['actual_target_usdcny']:.4f} | {row['common_error_share']:.1%} |")
    lines.extend(['','The forecast center is the geometric mean of institution forecasts, matching the project\'s use of log forecasts. The common share is the squared error of the mean log forecast divided by mean squared institution error. It is calculated separately for each raw case.','',
        '### Suggested presentation sequence','',
        '1. Point to the blue dots and side intervals. They show how far institutions are from each other. The intervals cover the middle 80% of forecasts; they are not confidence intervals.',
        '2. Introduce the red lines. They show what actually happened at each target fixing date.',
        '3. Point to the orange brackets. The forecast center can remain far from the realization even when many forecasts are close together.','',
        '**Suggested wording:** "Disagreement describes the spread of forecasts across institutions. Forecast accuracy also depends on where the forecast distribution sits relative to the realized exchange rate. Institutions can make similar forecasts and still share a large forecast error."','',
        '## Interpretation and scope','',
        'The three targets share one observation day but have different remaining horizons and institution availability. These are purposive illustrations of the 2017 episode, not evidence that every institution was wrong or an estimate of how frequently this happens. The raw-case accounting shares do not decompose the FE-adjusted quarterly lines. Target fixings are inherited active-project benchmarks; their original publication vintages were not reconstructed here.','',
        '## Files and rebuild','',
        '- Primary PNGs: quarterly_disagreement_vs_accuracy.png and three_target_cases.png.',
        '- Matching vector PDFs: output/pdf/.',
        '- Saved plotting tables, canonical results, actual-data codebook and execution records: output/.',
        '- Detailed definitions: docs/specification.md. Current handoff: docs/handoff.md.','',
        'From this folder, using the existing recorded runtime:','',
        '```bash','/usr/local/bin/python3.13 code/build_presentation.py --config config/presentation.json',
        '/usr/local/bin/python3.13 code/verify_presentation.py','```','',
        'Rebuilding resets visual inspection to pending. Inspect the two freshly rendered figures before marking it passed. Existing main inputs, estimates and figures are protected by checksums. The runtime is recorded; it is not a resolved dependency lock.'])
    (BASE/'README.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    handoff=['# Presentation handoff','',f"Completed numerical build for {results['spec_id']}.",'',
        'The user requested exactly two English figures in this folder: one quarterly comparison and one horizontally arranged three-target case figure with a vertical USD/CNY axis. The selected cases all use observation date '+results['observation_date']+'.','',
        'The main results were read rather than re-estimated. Case plotting values and raw accounting components were reconstructed from the protected institution observations and compared with the saved diagnostic cells.','',
        'Authority: output/results.json and the three plotting tables. README.md and this handoff are generated; do not hand-edit reported numbers. Parameter choices are in config/presentation.json; definitions and selection limits are in docs/specification.md.','',
        'Actual input/code/config/environment identities are in output/run_metadata.json. Numerical checks are in output/validation.json; independent saved-output checks are in output/independent_validation.json after running the verifier. Visual review is recorded separately and is reset by a rebuild. SOURCE_MANIFEST.csv is the current module inventory.','',
        'Existing project context is preserved in output/audit/context_snapshots/. The immutable protection baseline is output/audit/protection_before.json. These export views do not change any existing model specification or source data.']
    (BASE/'docs/handoff.md').write_text('\n'.join(handoff)+'\n',encoding='utf-8')


def refresh_manifest(*, files: dict[str,Path]) -> None:
    records=[]
    for path in sorted(BASE.rglob('*')):
        if not path.is_file() or path==BASE/'SOURCE_MANIFEST.csv' or '__pycache__' in path.parts: continue
        records.append({'path':str(path.relative_to(BASE)),'role':'module_file','sha256':digest(path),'size_bytes':path.stat().st_size})
    for name,path in files.items():
        records.append({'path':os.path.relpath(path,BASE),'role':f'protected_input:{name}','sha256':digest(path),'size_bytes':path.stat().st_size})
    pd.DataFrame(records).to_csv(BASE/'SOURCE_MANIFEST.csv',index=False)


def main() -> None:
    parser=argparse.ArgumentParser();parser.add_argument('--config',type=Path,default=BASE/'config/presentation.json');args=parser.parse_args()
    config_path=args.config.resolve();config=json.loads(config_path.read_text());OUTPUT.mkdir(parents=True,exist_ok=True)
    files=source_files(config=config);hashes={name:digest(path) for name,path in files.items()};check_sources(files=files,hashes=hashes)
    quarterly=quarterly_view(files=files);summary,points=case_views(files=files,config=config)
    tables={'quarterly_comparison':quarterly,'case_summary':summary,'case_forecasts':points}
    for name,table in tables.items():table.to_csv(OUTPUT/f'{name}.csv',index=False)
    actual_codebook(tables=tables).to_csv(OUTPUT/'codebook.csv',index=False)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':14,'axes.spines.top':False,'axes.spines.right':False})
    draw_quarters(table=quarterly,config=config);draw_cases(summary=summary,points=points,config=config)
    highlighted=quarterly.loc[quarterly.quarter.eq(config['highlight_quarter'])].iloc[0]
    results={'spec_id':config['spec_id'],'quarters':len(quarterly),'highlight_quarter':config['highlight_quarter'],
        'highlight_disagreement_bp':float(highlighted.forecast_disagreement_fe_bp),'highlight_rmse_bp':float(highlighted.rmse_fe_bp),
        'observation_date':summary.date.iloc[0],'cases':summary.to_dict('records'),'selection_reason':config['selection_reason'],
        'scope':'Current main FE comparison plus three raw single-cell illustrations; no estimators rerun'}
    save_json(path=OUTPUT/'results.json',value=results)
    # Reload canonical numbers for the document stage.
    write_documents(results=json.loads((OUTPUT/'results.json').read_text()),config=config)
    if any(digest(files[name])!=expected for name,expected in hashes.items()):raise ValueError('Input changed during build')
    protected_count=protection_check()
    validation={'status':'passed','checked_at_utc':datetime.now(timezone.utc).isoformat(),'quarter_keys_unique':True,'all_24_quarters_exact_source_values':True,
        'three_distinct_targets':True,'one_observation_date':True,'all_available_institutions_retained':True,'case_foreign_keys_valid':True,
        'raw_disagreement_and_rmse_match_saved_cells':True,'individual_errors_match_source':True,'raw_single_cell_accounting_identities':True,
        'source_inputs_unchanged':True,'protected_scientific_assets_unchanged':protected_count,'randomness':'none'}
    save_json(path=OUTPUT/'validation.json',value=validation)
    artifacts=[*BASE.glob('*.png'),*(OUTPUT/'pdf').glob('*.pdf'),*OUTPUT.glob('*.csv'),OUTPUT/'results.json',BASE/'README.md',BASE/'docs/handoff.md',OUTPUT/'validation.json']
    metadata={'spec_id':config['spec_id'],'generated_at_utc':datetime.now(timezone.utc).isoformat(),'actual_command':sys.argv,'effective_config':config,
        'inputs':{name:{'path':str(path.relative_to(ROOT)),'sha256':hashes[name]} for name,path in files.items()},
        'code_sha256':digest(Path(__file__)),
        'supporting_code_sha256':{'code/verify_presentation.py':digest(BASE/'code/verify_presentation.py')},
        'config_sha256':digest(config_path),'specification_sha256':digest(BASE/'docs/specification.md'),
        'python_executable':sys.executable,'python':sys.version,'platform':platform.platform(),'packages':{'numpy':np.__version__,'pandas':pd.__version__,'matplotlib':matplotlib.__version__},
        'environment_lock':'No resolved project lock; existing runtime used without installing packages','version_control':'No root Git checkout; execution identities recorded as SHA-256',
        'estimation':'None; verified saved main series and observed forecast rows are presentation inputs','visual_inspection':'pending',
        'output_sha256':{str(path.relative_to(BASE)):digest(path) for path in artifacts}}
    save_json(path=OUTPUT/'run_metadata.json',value=metadata);refresh_manifest(files=files)
    print(json.dumps({'figures':2,'quarters':len(quarterly),'observation_date':summary.date.iloc[0],'cases':summary[['target_id','institutions','forecast_center_usdcny','actual_target_usdcny']].to_dict('records'),'validation':validation},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
