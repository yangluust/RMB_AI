"""Independent FD20/Trend20 replication. Specification: each module's docs/specification.md.

Import existing estimators without calling their write-owning main entry points.
All writes are confined to the explicitly configured new replication directory.
"""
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
import numpy as np
import pandas as pd
from scipy import linalg, stats
import scipy
import statsmodels
import statsmodels.formula.api as smf

ROOT = Path(__file__).resolve().parents[2]
KEY = ['date', 'company', 'target_id']
STATES = ['low', 'mid', 'high']
COLORS = {'low': '#2D6283', 'mid': '#8A9099', 'high': '#C74D4D'}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def json_write(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str, allow_nan=False) + '\n')


def imported(path, name):
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def save(frame, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if str(path).endswith('.gz'):
        frame.to_csv(path, index=False, date_format='%Y-%m-%d', compression={'method': 'gzip', 'mtime': 0})
    else:
        frame.to_csv(path, index=False, date_format='%Y-%m-%d')


def unique_dates(frame, columns):
    assert not frame.groupby('date')[columns].nunique(dropna=False).gt(1).any().any(), 'Conflicting date facts'
    return frame[['date'] + columns].drop_duplicates('date').sort_values('date').reset_index(drop=True)


def construct_state(*, calendar, config, daily=None):
    """Preserve calendar gaps; windows use positions on the complete fixing calendar."""
    out = calendar.sort_values('fixing_day_index').reset_index(drop=True).copy()
    assert out.fixing_day_index.diff().dropna().eq(1).all(), 'Nonconsecutive fixing calendar'
    w, lag = config['window_fixing_days'], config['lag_fixing_days']
    assert w == 20 and lag == 1, 'This authorized build uses exactly t-20 through t-1'
    if config['indicator'] == 'fd20':
        assert daily is not None and not daily.fixing_date.duplicated().any()
        out = out.merge(daily.rename(columns={'fixing_date': 'date'}), on='date', how='left', validate='one_to_one')
        values = out.daily_fd_log
        available = pd.to_datetime(out.information_available_fixing_date)
        out['daily_component_log'] = values
        out['window_information_available_date'] = pd.to_datetime(
            available.astype('datetime64[ns]').astype('int64').where(available.notna()).rolling(w, min_periods=w).max().shift(lag))
        for col in ['is_interpolated', 'is_short_segment_fill']:
            out['window_' + col + '_days'] = out[col].fillna(False).astype(int).rolling(w, min_periods=w).sum().shift(lag)
        out['window_in_sample_warmup_days'] = out.fd_origin.eq('in_sample_warmup').astype(int).rolling(w, min_periods=w).sum().shift(lag)
    else:
        assert config['indicator'] == 'trend20'
        values = out.px_close_1d_log_change
        out['daily_component_log'] = values
        out['window_information_available_date'] = out.date.shift(lag)
    out['window_first_fixing_date'] = out.date.shift(w + lag - 1)
    out['window_last_fixing_date'] = out.date.shift(lag)
    out['window_observed_days'] = values.notna().astype(int).rolling(w, min_periods=w).sum().shift(lag)
    out['indicator_log'] = values.rolling(w, min_periods=w).sum().shift(lag)
    out['indicator_bp'] = out.indicator_log * config['bp_per_log_unit']
    out['state_available'] = out.indicator_log.notna()
    out['uses_retrospective_information'] = out.window_information_available_date.gt(out.window_last_fixing_date)
    out['missing_reason'] = np.where(out.state_available, '', np.where(out.window_first_fixing_date.isna(), 'insufficient_calendar_history', 'missing_daily_component_in_20_day_window'))
    if config['indicator'] == 'fd20':
        out.loc[~out.state_available, 'window_information_available_date'] = pd.NaT
    out['indicator'] = config['indicator_label']
    return out


def independent_window_check(*, table, config):
    w = config['window_fixing_days']
    expected = []
    daily = table.daily_component_log.to_numpy()
    for pos in range(len(table)):
        block = daily[max(0, pos-w):pos]
        expected.append(float(np.sum(block)) if len(block) == w and np.isfinite(block).all() else np.nan)
    np.testing.assert_allclose(table.indicator_log, expected, atol=1e-12, rtol=1e-10, equal_nan=True)
    valid = table.indicator_log.notna()
    assert table.loc[valid, 'window_observed_days'].eq(w).all()
    assert table.loc[valid, 'window_last_fixing_date'].lt(table.loc[valid, 'date']).all()
    error = 0.
    if config['indicator'] == 'trend20':
        prices = table.px_close_1d_log
        direct = prices.shift(1) - prices.shift(w+1)
        mask = valid & direct.notna()
        error = float((table.loc[mask, 'indicator_log']-direct[mask]).abs().max())
        assert error < 1e-10, 'Cumulative market returns fail price endpoint identity'
    return {'direct_20_term_sums': True, 'strictly_lagged_window': True, 'missing_windows_not_bridged': True,
            'price_endpoint_max_error_log': error}


def assign_states(*, panel, config):
    panel = panel.copy()
    dates = unique_dates(panel, ['indicator_log', 'indicator_bp'])
    dates = dates.dropna(subset=['indicator_log']).copy()
    lo, hi = dates.indicator_log.quantile(config['state_quantiles'])
    assert np.isfinite([lo, hi]).all() and lo < hi
    panel['state'] = np.select([panel.indicator_log.le(lo), panel.indicator_log.gt(hi)], ['low', 'high'], default='mid')
    panel.loc[panel.indicator_log.isna(), 'state'] = None
    panel['horizon_state'] = panel.horizon_month_21d.astype(int).astype(str).str.zfill(2) + '_' + panel.state
    dates['state'] = np.select([dates.indicator_log.le(lo), dates.indicator_log.gt(hi)], ['low', 'high'], default='mid')
    return panel, dates, {'q25_log': float(lo), 'q75_log': float(hi), 'q25_bp': float(lo*config['bp_per_log_unit']),
                          'q75_bp': float(hi*config['bp_per_log_unit']), 'unique_dates': len(dates),
                          'dates_by_state': dates.state.value_counts().to_dict()}


def quarter_means(dates):
    return dates.assign(quarter=dates.date.dt.to_period('Q').astype(str)).groupby('quarter').agg(
        indicator_mean_bp=('indicator_bp', 'mean'), indicator_dates=('date', 'size')).reset_index()


def horizon_columns(frame):
    out = frame.copy()
    out['horizon_month_21d'] = out.horizon_state.str[:2].astype(int)
    out['state'] = out.horizon_state.str[3:]
    return out


def support_table(panel, config):
    names = ['quarter', 'horizon_month_21d', 'state']
    grouped = panel.groupby(names, observed=True).agg(observations=('date', 'size'), fixing_dates=('date', 'nunique'))
    grid = pd.MultiIndex.from_product([sorted(panel.quarter.unique()), config['horizons'], config['states']], names=names)
    return grouped.reindex(grid, fill_value=0).reset_index()


def finite_correlation(quarter, dependent):
    valid = quarter[[dependent, 'indicator_mean_bp']].dropna()
    value = valid[dependent].corr(valid.indicator_mean_bp)
    return float(value) if pd.notna(value) else None


def draw_consensus_quarter(*, quarter, title, ylabel, folder, stem, config):
    """Render the stored gap slope and its CI, matching the volatility presentation."""
    required = ['quarter', 'beta', 'ci95_lower', 'ci95_upper']
    assert not quarter.quarter.duplicated().any()
    assert np.isfinite(quarter[required[1:]].to_numpy()).all()
    assert quarter.ci95_lower.le(quarter.beta).all()
    assert quarter.beta.le(quarter.ci95_upper).all()
    fig, ax = plt.subplots(figsize=(12, 7.25), dpi=160)
    x = np.arange(len(quarter))
    ax.fill_between(x, quarter.ci95_lower, quarter.ci95_upper,
                    color='#A5A8AD', alpha=.45, label='95% confidence interval')
    ax.plot(x, quarter.beta, color='#20252B', lw=1.8, marker='o', ms=3,
            label='Signed-gap coefficient')
    ax.axhline(0, color='#73808D', ls='--', lw=.8)
    ticks = sorted(set(range(0, len(quarter), 2)) | {len(quarter)-1})
    ax.set_xticks(ticks, quarter.quarter.iloc[ticks], rotation=45, ha='right')
    ax.set_xlabel('Decision quarter'); ax.set_ylabel(ylabel)
    ax.grid(axis='y', alpha=.25); ax.spines[['top', 'right']].set_visible(False)
    ax.legend(frameon=False, loc='upper left', fontsize=9)
    fig.suptitle(f'{title} across Quarters | {config["indicator_label"]} Sample',
                 x=.08, y=.97, ha='left', fontsize=17, fontweight='bold', color='#17365D')
    note = ('Separate quarterly LPMs; institution and 21-fixing-day horizon FE.\n'
            'g = old log forecast minus pre-decision leave-one-out consensus, in 100 bp units.\n'
            'Nonrevisions coded zero. Pointwise 95% fixing-date-clustered CR1 with t(G-1).')
    fig.text(.08, .03, note, fontsize=9, color='#596579')
    fig.subplots_adjust(left=.11, right=.97, bottom=.28, top=.87)
    for ext in ['png', 'pdf']:
        fig.savefig(folder/f'{stem}_across_quarters_h252.{ext}', facecolor='white')
    return fig


def draw(*, quarter, horizon, dependent, title, ylabel, folder, stem, config, note, interval=False):
    """All figures read canonical saved display tables; signed right axes retain negatives."""
    quarter = pd.read_csv(folder / f'{stem}_across_quarters_h252.csv')
    horizon = pd.read_csv(folder / f'{stem}_by_horizon_state_h252.csv')
    label = config['indicator_label']
    correlation = finite_correlation(quarter, dependent)
    scale = 100. if dependent == 'revision_frequency' else 1.
    if interval:
        fig = draw_consensus_quarter(quarter=quarter, title=title, ylabel=ylabel,
            folder=folder, stem=stem, config=config)
        plt.close(fig)
    else:
        draw_indicator_quarter(quarter=quarter, dependent=dependent, title=title,
            ylabel=ylabel, folder=folder, stem=stem, config=config, note=note,
            correlation=correlation, scale=scale)
    draw_horizon(horizon=horizon, dependent=dependent, title=title, ylabel=ylabel,
        folder=folder, stem=stem, config=config, note=note, interval=interval, scale=scale)
    return correlation


def draw_indicator_quarter(*, quarter, dependent, title, ylabel, folder, stem, config,
                           note, correlation, scale):
    label = config['indicator_label']
    fig, ax = plt.subplots(figsize=(12, 7.25), dpi=160)
    x = np.arange(len(quarter))
    line = ax.plot(x, quarter[dependent]*scale, 's--', color='#20252B', ms=4, lw=1.8, label=title)[0]
    rhs = ax.twinx()
    state_line = rhs.plot(x, quarter.indicator_mean_bp, 'o-', color='#2D72A6', lw=1.8, ms=3.5, label=f'Mean {label}')[0]
    rhs.axhline(0, color='#2D72A6', alpha=.25, lw=.7)
    rhs.set_ylabel(f'{label}: signed 20-day sum (log bp)', color='#2D72A6')
    rhs.tick_params(axis='y', colors='#2D72A6')
    ticks = sorted(set(range(0, len(quarter), 2)) | {len(quarter)-1})
    ax.set_xticks(ticks, quarter.quarter.iloc[ticks], rotation=45, ha='right')
    ax.set_xlabel('Observation / decision quarter'); ax.set_ylabel(ylabel)
    ax.grid(axis='y', color='#D8DEE7', lw=.7); ax.spines['top'].set_visible(False);rhs.spines['top'].set_visible(False)
    ax.legend([line, state_line], [title, f'Mean {label}'], frameon=False,
              loc='lower left', bbox_to_anchor=(0,1.025), ncol=2, borderaxespad=0, fontsize=9)
    ax.text(.98, .94, f'Corr = {correlation:.2f} ({len(quarter)} quarters)' if correlation is not None else 'Corr undefined', transform=ax.transAxes, ha='right', fontsize=10)
    fig.suptitle(f'{title} across Quarters | {label}', x=.075, y=.97, ha='left', fontsize=17, fontweight='bold', color='#17365D')
    fig.text(.075, .03, note + '\nBlue: equal-weight unique-date mean. Correlation is descriptive; samples follow indicator availability.', fontsize=9, color='#596579')
    fig.subplots_adjust(left=.10, right=.87, bottom=.29, top=.86)
    for ext in ['png', 'pdf']:fig.savefig(folder/f'{stem}_across_quarters_h252.{ext}', facecolor='white')
    plt.close(fig)


def draw_horizon(*, horizon, dependent, title, ylabel, folder, stem, config, note,
                 interval, scale):
    label = config['indicator_label']
    fig, ax = plt.subplots(figsize=(12, 7.25), dpi=160)
    for state, marker, text in zip(STATES, ['o', 's', '^'], ['Low (bottom 25%)', 'Mid (middle 50%)', 'High (top 25%)']):
        sub = horizon.loc[horizon.state.eq(state)].sort_values('horizon_month_21d')
        assert len(sub) == 12, 'Incomplete horizon/state display grid'
        hx = sub.horizon_month_21d.to_numpy()
        ax.plot(hx, sub[dependent]*scale, color=COLORS[state], marker=marker, lw=1.8, ms=4.5, label=text)
        if interval:ax.fill_between(hx, sub.ci95_lower, sub.ci95_upper, color=COLORS[state], alpha=.13)
        first = sub.loc[sub.horizon_month_21d.eq(1)]
        ax.scatter(first.horizon_month_21d, first[dependent]*scale, color='white', edgecolors=COLORS[state], marker=marker, s=36, zorder=5)
    ax.set_xlim(12.35,.65);ax.set_xticks(range(12,0,-1));ax.set_xlabel('Horizon (21 fixing-day months)');ax.set_ylabel(ylabel)
    ax.grid(axis='y',color='#D8DEE7',lw=.7);ax.spines[['top','right']].set_visible(False)
    ax.legend(frameon=False,fontsize=10,loc='lower right',bbox_to_anchor=(1,1.025),ncol=3,borderaxespad=0)
    fig.suptitle(f'{title} by Horizon | {label} State', x=.075, y=.97, ha='left', fontsize=17, fontweight='bold', color='#17365D')
    fig.text(.075,.03,note+'\nStates: signed indicator <= q25 / middle / > q75; not volatility groups. Hollow one-month points flag sparse support.',fontsize=9,color='#596579')
    fig.subplots_adjust(left=.10,right=.97,bottom=.23,top=.86)
    for ext in ['png','pdf']:fig.savefig(folder/f'{stem}_by_horizon_state_h252.{ext}',facecolor='white')
    plt.close(fig)


def size_or_frequency(*, panel, dates, estimator, folder, size, config, source_cfg):
    data = panel.loc[panel.state.notna()].copy()
    if size:
        data = data.loc[data.revision_event.eq(1)].copy(); data['revision_size_bp'] = data.revision_bp_step1.abs()
        assert data.revision_size_bp.gt(0).all()
    outcome = 'revision_size_bp' if size else 'revision_event'
    stem = 'revision_size' if size else 'revision_frequency'
    levels = [f'{h:02d}_{s}' for h in config['horizons'] for s in config['states']]
    folder.mkdir(parents=True, exist_ok=True)
    save(data[KEY+['quarter','horizon_month_21d','state','horizon_state','indicator_log','indicator_bp',outcome,'revision_bp_step1']].loc[:,lambda x:~x.columns.duplicated()], folder/'sample.csv.gz')
    models={}
    for name,groups,display in [('quarter',['company','horizon_month_21d','quarter'],'quarter'),('horizon_state',['company','quarter','horizon_state'],'horizon_state')]:
        refs={'company':sorted(data.company.unique())[0], 'quarter':sorted(data.quarter.unique())[0]}
        refs.update({'horizon_month_21d':str(int(data.horizon_month_21d.min()))} if display=='quarter' else {'horizon_state':'01_low'})
        kwargs=dict(group_keys=groups,display_key=display,display_levels=levels if display=='horizon_state' else None,
                    reference_levels=refs,model_name=name,tolerance=source_cfg['validation_tolerance'])
        if not size:kwargs['dependent']=outcome
        displayed, coefficients, info=estimator.fit_fe_levels(data,**kwargs)
        save(coefficients,folder/f'{stem}_{name}_coefficients.csv');save(info['cells'],folder/f'{stem}_{name}_model_cells.csv')
        models[name]=info['diagnostics']
        if display=='quarter':quarter=displayed.merge(quarter_means(dates),on='quarter',validate='one_to_one')
        else:horizon=horizon_columns(displayed)
    if size:
        quarter=quarter.rename(columns={'revision_size_bp':'revision_size_fe_bp'});horizon=horizon.rename(columns={'revision_size_bp':'revision_size_fe_bp'})
    dep='revision_size_fe_bp' if size else 'revision_frequency'
    save(quarter,folder/f'{stem}_across_quarters_h252.csv');save(horizon,folder/f'{stem}_by_horizon_state_h252.csv')
    save(support_table(data,config),folder/'support.csv')
    corr=draw(quarter=quarter,horizon=horizon,dependent=dep,title='Absolute Revision Size' if size else 'Revision Frequency',
              ylabel='FE-adjusted absolute revision size (log bp)' if size else 'FE-adjusted revision frequency (%)',folder=folder,stem=stem,config=config,
              note='Institution, observation-quarter and horizon/state FE. Reference-category levels; no clipping.\nSize conditions on corrected numerical revisions.' if size else 'Institution, observation-quarter and horizon/state FE. Reference-category levels; no clipping.\nFirst reports excluded; exact same-value updates are nonrevisions (corrected Step 1).')
    return {'rows':len(data),'dates':int(data.date.nunique()),'quarterly_correlation':corr,'models':models}


def accuracy(*, panel, calendar, estimator, folder, config, source_cfg):
    data=panel.copy()
    data['target_fixing_date']=pd.to_datetime(data.target_fixing_date)
    fixing=calendar[['date','central_parity_usdcny']].rename(columns={'date':'target_fixing_date','central_parity_usdcny':'target_level_usdcny'})
    data=data.merge(fixing,on='target_fixing_date',how='left',validate='many_to_one')
    eligible=data.risk_set_observed.eq(True)&data.horizon_fixing_days.le(source_cfg['max_horizon_fixing_days'])&data.target_level_usdcny.notna()&data.forecast_log.notna()
    data=data.loc[eligible].copy()
    before=len(data);data,dates,cuts=assign_states(panel=data,config=config);data=data.loc[data.state.notna()].copy()
    data['forecast_error_bp']=config['bp_per_log_unit']*(np.log(data.target_level_usdcny)-data.forecast_log)
    data['squared_error_bp2']=data.forecast_error_bp**2
    folder.mkdir(parents=True,exist_ok=True)
    save(data[KEY+['quarter','horizon_month_21d','state','horizon_state','indicator_log','indicator_bp','forecast_log','target_level_usdcny','forecast_error_bp','squared_error_bp2','revision_event']],folder/'sample.csv.gz')
    models={}
    for name,groups,display,controls in [('quarter',source_cfg['quarter_model']['aggregation'],'quarter',source_cfg['quarter_model']['controls']),('horizon',source_cfg['horizon_model']['aggregation'],'horizon_state',source_cfg['horizon_model']['controls'])]:
        cells=estimator.summarize_rmse(data=data,groups=groups)
        effects,diag=estimator.adjust_rmse(cells=cells,display=display,controls=controls,model=name,output=folder,tolerance=source_cfg['validation_tolerance_bp'])
        models[name]=diag
        if display=='quarter':quarter=effects.merge(quarter_means(dates),on='quarter',validate='one_to_one')
        else:horizon=horizon_columns(effects)
    stem='forecast_accuracy'
    save(quarter,folder/f'{stem}_across_quarters_h252.csv');save(horizon,folder/f'{stem}_by_horizon_state_h252.csv')
    save(dates,folder/'state_dates.csv');save(support_table(data,config),folder/'support.csv')
    corr=draw(quarter=quarter,horizon=horizon,dependent='rmse_fe_bp',title='Forecast Accuracy (RMSE)',ylabel='FE-adjusted RMSE (log bp)',folder=folder,stem=stem,config=config,note='Cell MSE -> raw RMSE -> institution/quarter/horizon-state FE WLS, weighted by row counts.\nCommon pooled nuisance FE mix; no second square root or clipping. Covered target fixings only.')
    return {'rows':len(data),'eligible_before_state':before,'excluded_missing_state':before-len(data),'dates':int(data.date.nunique()),'state_cutoffs':cuts,'quarterly_correlation':corr,'models':models}


def disagreement(*, panel, estimator, folder, config, source_cfg):
    s=source_cfg['sample'];data=panel.loc[panel.quarter.between(s['start_quarter'],s['end_quarter'])&panel.horizon_fixing_days.le(s['max_horizon_fixing_days'])&panel.risk_set_observed.astype(bool)&panel.forecast_log_lag1.notna()].copy()
    before=len(data);data,dates,cuts=assign_states(panel=data,config=config);data=data.loc[data.state.notna()].copy()
    cells=data.groupby(['date','target_id','quarter','horizon_month_21d','state','horizon_state'],observed=True).agg(
        institutions=('company','nunique'),forecast_log_sd_lag1=('forecast_log_lag1','std')).reset_index()
    assert cells.institutions.ge(2).all() and cells.forecast_log_sd_lag1.notna().all()
    cells['forecast_disagreement_bp']=config['bp_per_log_unit']*cells.forecast_log_sd_lag1
    folder.mkdir(parents=True,exist_ok=True)
    save(data[KEY+['quarter','horizon_month_21d','state','horizon_state','indicator_log','indicator_bp','forecast_log_lag1']],folder/'sample.csv.gz')
    save(cells,folder/'forecast_disagreement_cells_h252.csv');models={}
    for name,display,controls in [('quarterly','quarter',['horizon_month_21d']),('horizon_state','horizon_state',['quarter'])]:
        effects,coefficients,fitted,weights,diag=estimator.standardize(cells=cells,outcome='forecast_disagreement_bp',display=display,controls=controls,tolerance=source_cfg['validation_tolerance'])
        models[name]=diag
        for kind,frame in [('coefficients',coefficients),('model_cells',fitted),('standardization_weights',weights)]:save(frame,folder/f'forecast_disagreement_{name}_{kind}.csv')
        if display=='quarter':quarter=effects.merge(quarter_means(dates),on='quarter',validate='one_to_one')
        else:horizon=horizon_columns(effects)
    stem='forecast_disagreement'
    save(quarter,folder/f'{stem}_across_quarters_h252.csv');save(horizon,folder/f'{stem}_by_horizon_state_h252.csv')
    save(dates,folder/'state_dates.csv');save(support_table(data,config),folder/'support.csv')
    corr=draw(quarter=quarter,horizon=horizon,dependent='forecast_disagreement_fe_bp',title='Forecast Disagreement',ylabel='FE-adjusted disagreement (log bp)',folder=folder,stem=stem,config=config,note='Sample SD of inherited log forecasts within date x target cells, multiplied by 10,000.\nEqual cell weights; quarter/horizon-state FE; common pooled nuisance mix. No institution/target FE.')
    return {'rows':len(data),'eligible_before_state':before,'excluded_missing_state':before-len(data),'date_target_cells':len(cells),'dates':int(data.date.nunique()),'state_cutoffs':cuts,'quarterly_correlation':corr,'models':models}


def alignment_quarters(*, frame, direction):
    """Same quarterly source specification; generalizes its fixed 24-quarter assertion."""
    rows=[]
    for quarter,cell in frame.groupby('quarter',sort=True):
        model=smf.ols(f'{direction} ~ g_100bp + C(company) + C(horizon_month_21d)',data=cell).fit()
        assert model.model.rank==model.model.exog.shape[1],f'Rank deficient alignment in {quarter}'
        fit=model.get_robustcov_results(cov_type='cluster',groups=cell.date,use_correction=True,df_correction=True,use_t=True)
        idx=model.model.exog_names.index('g_100bp');beta=float(fit.params[idx]);se=float(fit.bse[idx]);g=cell.date.nunique();critical=float(stats.t.ppf(.975,g-1))
        assert np.isfinite([beta,se]).all() and se>0
        rows.append({'quarter':quarter,'beta':beta,'clustered_se':se,'ci95_lower':beta-critical*se,'ci95_upper':beta+critical*se,'p_value':float(fit.pvalues[idx]),'observations':len(cell),'fixing_date_clusters':int(g),'design_rank':int(model.model.rank)})
    return pd.DataFrame(rows)


def consensus(*, panel, estimator, folder, config, source_cfg):
    panel,dates,cuts=assign_states(panel=panel,config=config)
    data=panel.loc[panel.pre_revision_consensus_gap_log.notna()&panel.state.notna()].copy()
    assert data.upward.add(data.downward).eq(data.revision_event).all()
    assert np.allclose(data.g_100bp,100*(data.forecast_log_lag1-data.loo_consensus_log_mean_lag1))
    data['volatility_state_tminus1']=data.state  # explicit adapter for inherited estimator's output field name
    folder.mkdir(parents=True,exist_ok=True)
    save(data[KEY+['quarter','horizon_month_21d','state','horizon_state','indicator_log','indicator_bp','g_100bp','upward','downward','revision_event','forecast_log_lag1','loo_consensus_log_mean_lag1']],folder/'sample.csv.gz')
    save(dates,folder/'state_dates.csv');save(support_table(data,config),folder/'support.csv')
    result={'rows':len(data),'dates':int(data.date.nunique()),'state_cutoffs':cuts,'directions':{}}
    for direction in ['upward','downward']:
        quarter=alignment_quarters(frame=data,direction=direction).merge(quarter_means(dates),on='quarter',validate='one_to_one')
        horizon,coef,cov,meta=estimator.fit_horizon_state(data,direction,source_cfg['validation_tolerance'])
        horizon=horizon.rename(columns={'volatility_state_tminus1':'state'})
        stem=f'consensus_{direction}_effect'
        save(quarter,folder/f'{stem}_across_quarters_h252.csv');save(horizon,folder/f'{stem}_by_horizon_state_h252.csv')
        save(coef,folder/f'consensus_{direction}_horizon_coefficients.csv');cov.to_csv(folder/f'consensus_{direction}_horizon_covariance.csv',index_label='term')
        corr=draw(quarter=quarter,horizon=horizon,dependent='beta',title=f'Consensus Alignment: {direction.title()}',ylabel='Probability change per 100 bp signed consensus gap',folder=folder,stem=stem,config=config,interval=True,note='Signed-gap slopes; institution and horizon FE within quarters; institution/quarter/horizon-state FE pooled.\nPointwise 95% fixing-date-clustered CR1 intervals with t(G-1). Nonrevisions coded zero.')
        result['directions'][direction]={'quarterly_correlation':corr,'model':meta}
    return result


def independent_model_checks(folder):
    """Reconstruct designs from actual saved cells; independent SciPy QR solver."""
    records=[]
    for module,stem,outcome,groupspec in [
        ('Revision Frequency','revision_frequency','raw_mean',[('quarter',['company','horizon_month_21d','quarter']),('horizon_state',['company','quarter','horizon_state'])]),
        ('Revision Size','revision_size','raw_mean',[('quarter',['company','horizon_month_21d','quarter']),('horizon_state',['company','quarter','horizon_state'])])]:
        for model,groups in groupspec:
            cells=pd.read_csv(folder/module/'output'/f'{stem}_{model}_model_cells.csv')
            parts=[np.ones((len(cells),1))]
            for col in groups:parts.append(pd.get_dummies(cells[col].astype(str),drop_first=True,dtype=float).to_numpy())
            x=np.column_stack(parts);sw=np.sqrt(cells.observations.to_numpy());y=cells[outcome].to_numpy()
            beta=linalg.lstsq(x*sw[:,None],y*sw,lapack_driver='gelsy')[0]
            fitted_col='fitted_revision_size_bp' if module=='Revision Size' else 'fitted_revision_frequency'
            error=float(np.max(np.abs(x@beta-cells[fitted_col])))
            assert error<1e-7
            records.append({'module':module,'model':model,'scipy_qr_max_fit_error':error})
    for model,groups in [('quarter',['company','horizon_month_21d','quarter']),('horizon',['company','quarter','horizon_state'])]:
        cells=pd.read_csv(folder/'Forecast Accuracy/output'/f'forecast_accuracy_{model}_rmse_cells_h252.csv')
        parts=[np.ones((len(cells),1))]+[pd.get_dummies(cells[c].astype(str),drop_first=True,dtype=float).to_numpy() for c in groups]
        x=np.column_stack(parts);sw=np.sqrt(cells.observations.to_numpy());beta=linalg.lstsq(x*sw[:,None],cells.rmse_raw_bp.to_numpy()*sw,lapack_driver='gelsy')[0]
        error=float(np.max(np.abs(x@beta-cells.fitted_rmse_bp)));assert error<1e-7
        np.testing.assert_allclose(cells.rmse_raw_bp**2,cells.mse_bp2,atol=1e-7,rtol=1e-10)
        records.append({'module':'Forecast Accuracy','model':model,'scipy_qr_max_fit_error':error,'rmse_identity':True})
    # Disagreement is recomputed from the exported underlying inherited forecasts.
    raw=pd.read_csv(folder/'Forecast Disagreement/output/sample.csv.gz')
    expected=raw.groupby(['date','target_id']).forecast_log_lag1.std()*10000
    cells=pd.read_csv(folder/'Forecast Disagreement/output/forecast_disagreement_cells_h252.csv').set_index(['date','target_id'])
    np.testing.assert_allclose(cells.forecast_disagreement_bp,expected.reindex(cells.index),atol=1e-8,rtol=1e-10)
    records.append({'module':'Forecast Disagreement','raw_sample_sd_recomputed':True})
    for model,display,controls in [('quarterly','quarter',['horizon_month_21d']),('horizon_state','horizon_state',['quarter'])]:
        parts=[np.ones((len(cells),1))]
        rawcells=cells.reset_index()
        factors=controls+[display];levels={};slices={};start=1
        for col in factors:
            levels[col]=sorted(rawcells[col].unique())
            block=pd.get_dummies(pd.Categorical(rawcells[col],categories=levels[col]),drop_first=True,dtype=float).to_numpy()
            slices[col]=slice(start,start+block.shape[1]);start+=block.shape[1];parts.append(block)
        x=np.column_stack(parts);beta=linalg.lstsq(x,rawcells.forecast_disagreement_bp.to_numpy(),lapack_driver='gelsy')[0]
        saved_fit=pd.read_csv(folder/'Forecast Disagreement/output'/f'forecast_disagreement_{model}_model_cells.csv')
        error=float(np.max(np.abs(x@beta-saved_fit.fitted_disagreement_bp)))
        assert error<1e-7
        output_file='forecast_disagreement_across_quarters_h252.csv' if display=='quarter' else 'forecast_disagreement_by_horizon_state_h252.csv'
        display_values=pd.read_csv(folder/'Forecast Disagreement/output'/output_file).set_index(display)
        for pos,level in enumerate(levels[display]):
            row=x.mean(axis=0);row[slices[display]]=0
            if pos:row[slices[display].start+pos-1]=1
            assert abs(float(row@beta)-display_values.loc[level,'forecast_disagreement_fe_bp'])<1e-7
        records.append({'module':'Forecast Disagreement','model':model,'scipy_qr_max_fit_error':error,'pooled_display_levels_verified':True})
    return records


def generate_codebook(base):
    meanings={'date':'Observation fixing date (not forecast target date)','indicator_log':'Signed sum of 20 daily components over t-20,...,t-1; natural-log units',
              'indicator_bp':'indicator_log multiplied by 10,000; signed log basis points','state':'low <= module unique-date q25; high > q75; middle otherwise',
              'horizon_state':'Joint 21-fixing-day horizon bin and signed indicator quantile category',
              'window_information_available_date':'Latest information date among all 20 components; retrospective FD flags retained',
              'window_observed_days':'Nonmissing daily components in the required window; exactly 20 required',
              'horizon_month_21d':'ceil(remaining fixing days / 21); not a calendar-month horizon',
              'forecast_log_lag1':'Inherited institution log forecast, with authorized sample-entry lag recovery',
              'g_100bp':'100 * (inherited log forecast - inherited leave-one-out log consensus)',
              'rmse_fe_bp':'FE-adjusted cell RMSE; no second square root or clipping',
              'forecast_disagreement_fe_bp':'Adjusted raw cell sample SD at pooled nuisance distribution, log bp',
              'beta':'Signed-consensus-gap slope: probability change per 100 bp gap (consensus display tables)',
              'indicator_mean_bp':'Equal-weight mean across unique valid dates in the indicated quarter'}
    rows=[]
    paths=[base/'output/state_daily.csv']+list(base.glob('*/output/*sample.csv.gz'))+list(base.glob('*/output/*h252.csv'))
    for path in paths:
        table=pd.read_csv(path)
        for col in table:
            v=table[col];item={'table':str(path.relative_to(base)),'variable':col,'definition':meanings.get(col,'See docs/specification.md and inherited module specification; saved model/support field'),
                              'dtype':str(v.dtype),'rows':len(v),'missing':int(v.isna().sum()),'unique':int(v.nunique())}
            if pd.api.types.is_numeric_dtype(v):
                item.update({k:float(z) if pd.notna(z) else None for k,z in [('mean',v.mean()),('sd',v.std()),('min',v.min()),('max',v.max())]})
            rows.append(item)
    save(pd.DataFrame(rows),base/'output/codebook.csv')


def main(default_config=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--config',type=Path,default=default_config)
    args=parser.parse_args();config_path=args.config.resolve();config=json.loads(config_path.read_text())
    base=ROOT/config['module_root'];out=base/'output';out.mkdir(parents=True,exist_ok=True)
    assert base.parent==ROOT and base.name!=config['source_root'], 'Output isolation failed'
    source=ROOT/config['source_root']
    def load_module(sub,name,file):return imported(source/sub/'code'/file,name)
    freq=load_module('Revision Frequency','state_source_frequency','build_revision_frequency.py')
    size=load_module('Revision Size','state_source_size','build_revision_size.py')
    acc=load_module('Forecast Accuracy','state_source_accuracy','build_forecast_accuracy.py')
    align=load_module('Consensus Alignment','state_source_alignment','build_consensus_alignment.py')
    dis=load_module('Forecast Disagreement','state_source_disagreement','fe_standardization.py')
    inputs=[ROOT/config[k] for k in ['fe_panel','consensus_panel','corrected_revision_audit']]
    input_id={str(p.relative_to(ROOT)):digest(p) for p in inputs}
    panel=pd.read_csv(inputs[0],low_memory=False,parse_dates=['date']);panel['quarter']=panel.date.dt.to_period('Q').astype(str)
    assert not panel.duplicated(KEY).any()
    calendar=unique_dates(panel,['fixing_day_index','central_parity_usdcny','px_close_1d_log','px_close_1d_log_change'])
    daily=None
    if config['indicator']=='fd20':
        selection_path=ROOT/config['daily_selection'];selection=json.loads(selection_path.read_text());chosen=ROOT/selection['interpolated']['path']
        assert digest(chosen)==selection['interpolated']['sha256'],'Selected daily FD hash mismatch'
        daily=pd.read_csv(chosen,parse_dates=['fixing_date','information_available_fixing_date'])
        assert int(daily.is_short_segment_fill.sum())==28 and daily.is_interpolated.sum()>0
        assert daily.fd_origin.eq('in_sample_short_segment').sum()==28
        input_id[str(chosen.relative_to(ROOT))]=digest(chosen);input_id[str(selection_path.relative_to(ROOT))]=digest(selection_path)
    state=construct_state(calendar=calendar,config=config,daily=daily)
    validation=independent_window_check(table=state,config=config)
    save(state,out/'state_daily.csv')
    indicator_cols=['date','indicator_log','indicator_bp','state_available']
    panel=panel.merge(state[indicator_cols],on='date',how='left',validate='many_to_one')
    settings={}
    for module,file in [('Revision Frequency','revision_frequency'),('Revision Size','revision_size'),('Forecast Accuracy','forecast_accuracy'),('Consensus Alignment','consensus_alignment'),('Forecast Disagreement','forecast_disagreement')]:
        cfgpath=source/module/'config'/f'{file}.json';settings[module]=json.loads(cfgpath.read_text());input_id[str(cfgpath.relative_to(ROOT))]=digest(cfgpath)
    s=settings['Revision Frequency']['sample']
    risk=panel.loc[panel.quarter.between(s['start_quarter'],s['end_quarter'])&panel.risk_set_observed.astype(bool)&panel.horizon_fixing_days.le(config['max_horizon_fixing_days'])].copy()
    risk,revision_audit=freq.apply_corrected_revision_definition(risk,audit_path=ROOT/config['corrected_revision_audit'])
    before=len(risk);risk,dates,cuts=assign_states(panel=risk,config=config);risk=risk.loc[risk.state.notna()].copy()
    outputs={}
    for module,est,is_size in [('Revision Frequency',freq,False),('Revision Size',size,True)]:
        print(f'{config["indicator_label"]}: {module}',flush=True)
        folder=base/module/'output';folder.mkdir(parents=True,exist_ok=True);save(dates,folder/'state_dates.csv')
        outputs[module]=size_or_frequency(panel=risk,dates=dates,estimator=est,folder=folder,size=is_size,config=config,source_cfg=settings[module])
        outputs[module].update(state_cutoffs=cuts,eligible_risk_set_before_state=before,risk_set_missing_state=before-len(risk),revision_audit=revision_audit)
    print(f'{config["indicator_label"]}: Forecast Accuracy',flush=True)
    outputs['Forecast Accuracy']=accuracy(panel=panel,calendar=calendar,estimator=acc,folder=base/'Forecast Accuracy/output',config=config,source_cfg=settings['Forecast Accuracy'])
    con=pd.read_csv(ROOT/config['consensus_panel'],low_memory=False,parse_dates=['date'])
    con=con.drop(columns=['horizon_state','volatility_state_tminus1'],errors='ignore').merge(state[indicator_cols],on='date',how='left',validate='many_to_one')
    assert not con.duplicated(KEY).any()
    print(f'{config["indicator_label"]}: Forecast Disagreement',flush=True)
    outputs['Forecast Disagreement']=disagreement(panel=con,estimator=dis,folder=base/'Forecast Disagreement/output',config=config,source_cfg=settings['Forecast Disagreement'])
    print(f'{config["indicator_label"]}: Consensus Alignment',flush=True)
    outputs['Consensus Alignment']=consensus(panel=con,estimator=align,folder=base/'Consensus Alignment/output',config=config,source_cfg=settings['Consensus Alignment'])
    checks=independent_model_checks(base)
    for module in outputs:
        json_write(base/module/'output/results.json',outputs[module])
    generate_codebook(base)
    code_paths=[Path(__file__),Path(__file__).with_name('verify_state_replication.py'),base/'code/build_state_replication.py',ROOT/'Two-Part Process Validation/Step 1 Zero Nonzero Revision Distribution/code/corrected_revision_definition.py']
    code_paths.extend(source/m/'code'/f for m,f in [('Revision Frequency','build_revision_frequency.py'),('Revision Size','build_revision_size.py'),('Forecast Accuracy','build_forecast_accuracy.py'),('Consensus Alignment','build_consensus_alignment.py'),('Forecast Disagreement','fe_standardization.py')])
    assert all(digest(ROOT/p)==h for p,h in input_id.items()),'Input changed during build'
    meta={'generated_at_utc':datetime.now(timezone.utc).isoformat(),'effective_config':config,'inherited_configs':settings,'command':sys.argv,
          'runtime':{'executable':sys.executable,'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__,'matplotlib':matplotlib.__version__,'scipy':scipy.__version__,'statsmodels':statsmodels.__version__},
          'input_sha256':input_id,'code_sha256':{str(p.relative_to(ROOT)):digest(p) for p in code_paths},'config_sha256':digest(config_path),
          'modules':outputs,'state_validation':validation,'independent_model_checks':checks,'visual_qa':'pending','limitations':config['limitations']}
    json_write(out/'results.json',meta)
    json_write(out/'validation.json',{'passed':True,'window_checks':validation,'independent_models':checks,'inputs_unchanged':True,'visual_qa':'pending'})
    summary=['# '+config['indicator_label']+' state replication','', '已实际构建五项预测行为、12 张图。Low/Mid/High 是有符号指标的 q25/q75 分组。','',
             'FD 使用插值＋28 观测短段填补版本。存在事后信息；它是回顾性 state 指标。' if config['indicator']=='fd20' else 'Trend20 = log(P[t-1]) - log(P[t-21])；正值表示 USD/CNY 上升，即人民币贬值。','',
             '各模块继承原结果定义、权重和固定效应。只保留 state 完整的日期；与原波动率图的样本可能不同。','',
             '| 模块 | 实际估计行数 | 日期数 |','|---|---:|---:|']
    summary.extend(f'| {m} | {v["rows"]:,} | {v["dates"]:,} |' for m,v in outputs.items())
    summary+=['','图表目录：']
    for m,v in outputs.items():
        summary.append(f'\n## {m}\n')
        for p in sorted((base/m/'output').glob('*.png')):summary.append(f'![{p.stem}]({p.relative_to(base).as_posix()})\n')
    (base/'README.md').write_text('\n'.join(summary)+'\n')
    rows=[{'path':str(p.relative_to(ROOT)),'sha256':digest(p),'role':'input'} for p in [ROOT/k for k in input_id]]
    rows += [{'path':str(p.relative_to(ROOT)),'sha256':digest(p),'role':'shared_code'} for p in code_paths]
    rows += [{'path':str(p.relative_to(ROOT)),'sha256':digest(p),'role':'generated_or_recipe'} for p in base.rglob('*') if p.is_file() and p.name!='SOURCE_MANIFEST.csv' and '__pycache__' not in p.parts]
    save(pd.DataFrame(rows).drop_duplicates('path').sort_values('path'),base/'SOURCE_MANIFEST.csv')
    print(json.dumps({'indicator':config['indicator_label'],'completed':True,'state_dates':int(state.state_available.sum()),'modules':{m:v['rows'] for m,v in outputs.items()}}),flush=True)


if __name__=='__main__':main()
