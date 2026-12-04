#!/usr/bin/env python3
"""Read-only-input diagnostic; economic definitions live in ../docs/specification.md."""
from __future__ import annotations
import argparse, csv, hashlib, importlib.util, json, platform, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

BASE=Path(__file__).resolve().parents[1]
ROOT=BASE.parents[2]
KEY=['date','company','target_id']
CELL=['date','target_id']

def digest(path:Path)->str:
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def load_module(path:Path):
    spec=importlib.util.spec_from_file_location('shared_active_accuracy',path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def protection(config):
    paths=set()
    for name in config['protected_modules']:
        for p in (ROOT/name).rglob('*'):
            if p.is_file() and not p.is_relative_to(BASE) and p.suffix not in ['.pyc'] and p.name!='.DS_Store':paths.add(p)
    for k in ['input_fe_panel','input_consensus_panel']:paths.add(ROOT/config[k])
    return {str(p.relative_to(ROOT)):digest(p) for p in sorted(paths)}

def codebook(*,data:pd.DataFrame,name:str,out:Path):
    definitions={
      'forecast_basis':'current or recovered inherited forecast, both on the identical common rows',
      'date':'forecast observation date; distinct from target_fixing_date',
      'company':'upstream institution identifier',
      'target_id':'upstream forecast target identifier',
      'quarter':'calendar quarter of observation date',
      'horizon_month_21d':'ceiling of horizon_fixing_days / 21; fixing-day bin, not a calendar month',
      'forecast_log':'current upstream institution forecast in natural log USD/CNY',
      'forecast_log_lag1':'recovered inherited upstream forecast in natural log USD/CNY',
      'target_fixing_date':'upstream mapped fixing date for the forecast target',
      'target_level_usdcny':'realization from unique active-panel fixing on target_fixing_date; RMB per USD',
      'central_parity_usdcny':'observation-day fixing; RMB per USD',
      'forecast_error_bp':'log target fixing minus institution log forecast, multiplied by 10,000',
      'squared_error_bp2':'square of institution forecast_error_bp',
      'base_eligible':'configured risk-set, sample quarters, horizon ceiling and nonmissing volatility',
      'lag_recovered_from_warmup':'upstream lag recovery flag; missing if outside upstream panel scope',
      'volatility_observation_bp':'upstream lagged 20-day market-return SD on this observation date ×10,000',
      'dispersion_bp':'sample cross-sectional SD, denominator N-1, of institution log forecasts ×10,000',
      'dispersion_variance_bp2':'population variance, denominator N, used in the exact MSE identity',
      'common_error_bp':'actual target log fixing minus average institution log forecast, ×10,000',
      'common_squared_error_bp2':'square of common_error_bp; not a statistical bias estimator',
      'mse_bp2':'mean institution squared error in one date × target cell',
      'rmse_bp':'square root of cell mse_bp2',
      'mean_cell_rmse_bp':'equal-weight mean of date × target cell RMSEs within quarter',
      'sqrt_mean_mse_bp':'square root of the equal-weight mean date × target MSE within quarter',
      'pooled_row_rmse_bp':'sqrt of observation-count-weighted cell MSE, equivalent to all-row RMSE',
      'volatility_bp':'equal-weight unique-date average of lagged 20-day market-return SD ×10,000',
      'realized_future_change_bp':'log target fixing minus log observation-day fixing, ×10,000',
      'forecast_implied_change_bp':'log forecast minus log observation-day fixing, ×10,000',
      'is_original_disagreement_usable':'lagged forecast, risk set, horizon/sample limits, volatility available',
      'is_original_accuracy_usable':'current forecast, target realization, risk set, horizon/sample limits, volatility available',
      'is_common_sample':'both forecasts and realization available, at least configured institution count',
      'target_realization_missing':'target fixing date not observed in the active FE-panel fixing map',
      'population_variance_share':'dispersion variance divided by cell MSE; undefined at zero MSE',
    }
    rows=[]
    for col in data:
        x=data[col];r={'table':name,'variable':col,'definition':definitions.get(col,'See specification; upstream field or explicitly named diagnostic summary'),
                      'dtype':str(x.dtype),'rows':len(x),'missing':int(x.isna().sum()),'unique':int(x.nunique()),
                      'unit':'bp2' if col.endswith('bp2') else 'log basis points' if col.endswith('bp') else 'inherited / count / identifier'}
        if pd.api.types.is_numeric_dtype(x):
            z=x.astype(float);r.update(mean=float(z.mean()) if z.notna().any() else None,sd=float(z.std()) if z.notna().sum()>1 else None,
                                    min=float(z.min()) if z.notna().any() else None,max=float(z.max()) if z.notna().any() else None)
        rows.append(r)
    pd.DataFrame(rows).to_csv(out/f'{name}_codebook.csv',index=False)

def cells_from_rows(*,data:pd.DataFrame,basis:str,scale:float):
    data=data.copy();data['forecast_bp']=data['forecast_log' if basis=='current' else 'forecast_log_lag1']*scale
    data['actual_bp']=np.log(data.target_level_usdcny)*scale
    data['forecast_error_bp']=data.actual_bp-data.forecast_bp;data['squared_error_bp2']=data.forecast_error_bp**2
    data['realized_future_change_bp']=scale*(np.log(data.target_level_usdcny)-np.log(data.central_parity_usdcny))
    data['forecast_implied_change_bp']=data.forecast_bp-scale*np.log(data.central_parity_usdcny)
    grouped=data.groupby(CELL,observed=True,sort=True)
    for col in ['quarter','horizon_month_21d','target_level_usdcny','central_parity_usdcny','volatility_observation_bp']:
        if not grouped[col].nunique().eq(1).all():raise ValueError(f'Cell field {col} is not constant')
    c=grouped.agg(institutions=('company','nunique'),quarter=('quarter','first'),horizon_month_21d=('horizon_month_21d','first'),
        average_forecast_log=('forecast_bp',lambda v:v.mean()/scale),actual_target_level=('target_level_usdcny','first'),
        current_fixing_level=('central_parity_usdcny','first'),dispersion_bp=('forecast_bp','std'),
        dispersion_variance_bp2=('forecast_bp',lambda v:v.var(ddof=0)),mse_bp2=('squared_error_bp2','mean'),
        common_error_bp=('forecast_error_bp','mean'),realized_future_change_bp=('realized_future_change_bp','first'),
        forecast_implied_change_bp=('forecast_implied_change_bp','mean'),volatility_observation_bp=('volatility_observation_bp','first')).reset_index()
    c['average_forecast_level']=np.exp(c.average_forecast_log)
    c['common_squared_error_bp2']=c.common_error_bp**2;c['rmse_bp']=np.sqrt(c.mse_bp2)
    c['population_variance_share']=np.where(c.mse_bp2.gt(0),c.dispersion_variance_bp2/c.mse_bp2,np.nan)
    c['forecast_basis']=basis
    return data,c

def quarters_from_cells(*,cells:pd.DataFrame):
    q=cells.groupby('quarter',observed=True).agg(
       date_target_cells=('target_id','size'),dates=('date','nunique'),observations=('institutions','sum'),
       disagreement_mean_bp=('dispersion_bp','mean'),dispersion_variance_bp2=('dispersion_variance_bp2','mean'),
       common_squared_error_bp2=('common_squared_error_bp2','mean'),mse_bp2=('mse_bp2','mean'),
       mean_cell_rmse_bp=('rmse_bp','mean'),common_signed_error_bp=('common_error_bp','mean'),
       realized_future_change_bp=('realized_future_change_bp','mean'),forecast_implied_change_bp=('forecast_implied_change_bp','mean'),
       average_forecast_level=('average_forecast_level','mean'),average_target_fixing_level=('actual_target_level','mean'),
       average_current_fixing_level=('current_fixing_level','mean')
       ).reset_index()
    direction=cells.assign(missed_appreciation=cells.forecast_implied_change_bp.gt(0)&cells.realized_future_change_bp.lt(0))
    q=q.merge(direction.groupby('quarter').missed_appreciation.mean().rename('fraction_cells_forecast_weaker_but_realization_stronger').reset_index(),on='quarter',validate='one_to_one')
    dates=cells[['date','quarter','volatility_observation_bp']].drop_duplicates()
    if dates.date.duplicated().any():raise ValueError('Date-level volatility duplicates')
    q=q.merge(dates.groupby('quarter').volatility_observation_bp.mean().rename('volatility_bp').reset_index(),on='quarter',validate='one_to_one')
    q['sqrt_mean_mse_bp']=np.sqrt(q.mse_bp2);q['dispersion_rms_bp']=np.sqrt(q.dispersion_variance_bp2);q['common_error_rms_bp']=np.sqrt(q.common_squared_error_bp2)
    q['common_error_share']=q.common_squared_error_bp2/q.mse_bp2
    w=cells.copy()
    for col in ['dispersion_variance_bp2','common_squared_error_bp2','mse_bp2']:w[col+'_weighted']=w[col]*w.institutions
    weights=w.groupby('quarter')[[col+'_weighted' for col in ['dispersion_variance_bp2','common_squared_error_bp2','mse_bp2']]].sum().div(w.groupby('quarter').institutions.sum(),axis=0)
    weights=weights.rename(columns={col+'_weighted':'row_weighted_'+col for col in ['dispersion_variance_bp2','common_squared_error_bp2','mse_bp2']}).reset_index()
    q=q.merge(weights,on='quarter',validate='one_to_one');q['pooled_row_rmse_bp']=np.sqrt(q.row_weighted_mse_bp2)
    return q

def correlation_record(*,quarter:pd.DataFrame,metric:str,sample:str,basis:str,rows:int,cells:int):
    z=quarter[[metric,'volatility_bp']].dropna()
    return {'sample':sample,'forecast_basis':basis,'metric':metric,'pearson_r':float(z[metric].corr(z.volatility_bp)),
            'spearman_r':float(spearmanr(z[metric],z.volatility_bp).statistic),'quarters':len(z),'observations':rows,'date_target_cells':cells}

def validate_algebra(cells,quarter,observations,tol):
    e=np.abs(cells.mse_bp2-cells.dispersion_variance_bp2-cells.common_squared_error_bp2)
    q=np.abs(quarter.mse_bp2-quarter.dispersion_variance_bp2-quarter.common_squared_error_bp2)
    w=np.abs(quarter.row_weighted_mse_bp2-quarter.row_weighted_dispersion_variance_bp2-quarter.row_weighted_common_squared_error_bp2)
    sample_corrected=cells.dispersion_bp**2*(cells.institutions-1)/cells.institutions
    s=np.abs(sample_corrected-cells.dispersion_variance_bp2)
    temporal=np.abs(cells.common_error_bp-(cells.realized_future_change_bp-cells.forecast_implied_change_bp))
    out={'cell_identity_max_error_bp2':float(e.max()),'quarter_identity_max_error_bp2':float(q.max()),
         'weighted_identity_max_error_bp2':float(w.max()),'sample_population_correction_max_error_bp2':float(s.max()),
         'temporal_common_error_identity_max_error_bp':float(temporal.max())}
    if max(out.values())>tol:raise ValueError(f'Identity failed: {out}')
    # Independent loop on dispersed cells, recomputing squared error without group aggregators.
    direct_errors=[]
    for idx in np.linspace(0,len(cells)-1,25).astype(int):
        c=cells.iloc[idx];o=observations[(observations.date==c.date)&(observations.target_id==c.target_id)]
        value=sum((r.actual_bp-r.forecast_bp)**2 for r in o.itertuples())/len(o)
        direct_errors.append(abs(value-c.mse_bp2))
    out['independent_loop_mse_max_error_bp2']=float(max(direct_errors))
    if out['independent_loop_mse_max_error_bp2']>tol:raise ValueError('Independent mean-square check failed')
    return out

def run(config_path:Path):
    config=json.loads(config_path.read_text());out=BASE/'output';out.mkdir(exist_ok=True)
    before=protection(config);(out/'protection_before.json').write_text(json.dumps(before,indent=2))
    input_keys=['input_fe_panel','input_consensus_panel','input_accuracy_quarters','input_disagreement_quarters','shared_accuracy_code']
    inputs={k:{'path':config[k],'sha256':digest(ROOT/config[k])} for k in input_keys}
    scale=config['bp_per_log_unit'];vol=config['volatility_column'];sample=config['sample']
    cols=KEY+['forecast_log','forecast_log_lag1','target_fixing_date','central_parity_usdcny','horizon_fixing_days','horizon_month_21d','risk_set_observed',vol,'revision_event']
    p=pd.read_csv(ROOT/config['input_fe_panel'],usecols=cols,parse_dates=['date','target_fixing_date'])
    lag=pd.read_csv(ROOT/config['input_consensus_panel'],usecols=KEY+['forecast_log_lag1','lag_recovered_from_warmup'],parse_dates=['date'])
    if p.duplicated(KEY).any() or lag.duplicated(KEY).any():raise ValueError('Nonunique input keys')
    count=len(p);p=p.rename(columns={'forecast_log_lag1':'original_fe_forecast_log_lag1'}).merge(lag,on=KEY,how='left',validate='one_to_one',indicator='lag_join')
    if len(p)!=count:raise ValueError('Lag source join changed FE-panel row count')
    fixing=p[['date','central_parity_usdcny']].drop_duplicates()
    if fixing.date.duplicated().any() or not fixing.central_parity_usdcny.gt(0).all():raise ValueError('Fixing map not unique or positive')
    p=p.merge(fixing.rename(columns={'date':'target_fixing_date','central_parity_usdcny':'target_level_usdcny'}),on='target_fixing_date',how='left',validate='many_to_one')
    p['quarter']=p.date.dt.to_period('Q').astype(str);p['volatility_observation_bp']=p[vol]*scale
    p['base_eligible']=p.risk_set_observed.astype(bool)&p.horizon_fixing_days.le(sample['max_horizon_fixing_days'])&p.quarter.between(sample['start_quarter'],sample['end_quarter'])&p[vol].notna()
    if not p.loc[p.base_eligible,'lag_join'].eq('both').all():raise ValueError('Lag recovery source keys do not cover eligible diagnostic rows')
    p['target_realization_missing']=p.target_level_usdcny.isna()
    p['is_original_disagreement_usable']=p.base_eligible&p.forecast_log_lag1.notna()
    p['is_original_accuracy_usable']=p.base_eligible&p.forecast_log.notna()&p.target_level_usdcny.notna()
    p['is_common_sample']=p.is_original_disagreement_usable&p.is_original_accuracy_usable
    n=p[p.is_common_sample].groupby(CELL).company.nunique().rename('common_cell_institutions')
    p=p.merge(n,on=CELL,how='left',validate='many_to_one');p['is_common_sample']&=p.common_cell_institutions.ge(sample['minimum_institutions_per_cell'])
    membership=p[KEY+['quarter','horizon_month_21d','target_fixing_date','base_eligible','target_realization_missing','is_original_disagreement_usable','is_original_accuracy_usable','is_common_sample','lag_recovered_from_warmup']]
    membership.to_csv(out/'sample_membership.csv.gz',index=False,compression='gzip')
    codebook(data=membership,name='sample_membership',out=out)
    common=p[p.is_common_sample].copy();original_acc=p[p.is_original_accuracy_usable].copy()
    if common.empty:raise ValueError('Empty common sample')
    # Verify inherited values wherever the FE source already contains them; retain recovery as explicit.
    shared_lags=p.original_fe_forecast_log_lag1.notna() & p.lag_join.eq('both')
    if not np.allclose(p.loc[shared_lags,'original_fe_forecast_log_lag1'],p.loc[shared_lags,'forecast_log_lag1'],rtol=0,atol=1e-13):raise ValueError('Existing inherited values changed in recovered input')
    ad=pd.read_csv(ROOT/config['input_accuracy_quarters']);dd=pd.read_csv(ROOT/config['input_disagreement_quarters'])
    correlations=[];bridges=[];validation={}
    original_identities={}
    for label,stem in [('Forecast Accuracy','forecast_accuracy'),('Forecast Disagreement','forecast_disagreement')]:
        directory=ROOT/config['input_accuracy_quarters'] if label=='Forecast Accuracy' else ROOT/config['input_disagreement_quarters']
        module=directory.parents[1];meta=json.loads((module/'output'/f'{stem}_metadata.json').read_text())
        record={'source_input_sha256':digest(ROOT/(meta['input']['path'] if label=='Forecast Accuracy' else meta['input']['panel'])),
                'code_sha256':digest(module/'code'/f'build_{stem}.py'),'config_sha256':digest(module/'config'/f'{stem}.json')}
        expected={'source_input_sha256':meta['input']['sha256'] if label=='Forecast Accuracy' else meta['input']['panel_sha256'],
                  'code_sha256':meta['code_sha256'],'config_sha256':meta['config_sha256']}
        if record!=expected:raise ValueError(f'Upstream saved-run identity mismatch: {label}')
        original_identities[label]=record
    validation['original_run_input_code_config_identities_match']=original_identities
    correlations.append(correlation_record(quarter=dd.rename(columns={'lagged_fx_volatility_20d_mean_bp':'volatility_bp'}),metric='forecast_disagreement_raw_bp',sample='original_disagreement',basis='inherited',rows=int(p.is_original_disagreement_usable.sum()),cells=int(dd.disagreement_cells.sum())))
    for metric in ['rmse_raw_bp','rmse_fe_bp']:
        correlations.append(correlation_record(quarter=ad,metric=metric,sample='original_accuracy',basis='current',rows=len(original_acc),cells=-1))
    for label,mask in [('full',p.is_original_disagreement_usable),('covered_targets',p.is_original_disagreement_usable&p.target_level_usdcny.notna()),('common_inherited',p.is_common_sample)]:
        sub=p[mask];cc=sub.groupby(CELL).agg(d=('forecast_log_lag1',lambda x:x.std()*scale),quarter=('quarter','first')).reset_index()
        cc=cc[cc.d.notna()]
        qq=cc.groupby('quarter').d.mean().rename('disagreement_mean_bp').reset_index()
        dv=sub[['date','quarter','volatility_observation_bp']].drop_duplicates().groupby('quarter').volatility_observation_bp.mean().rename('volatility_bp').reset_index()
        qq=qq.merge(dv,on='quarter',validate='one_to_one');qq['bridge']=label;bridges.append(qq)
        correlations.append(correlation_record(quarter=qq,metric='disagreement_mean_bp',sample='bridge_'+label,basis='inherited',rows=len(sub),cells=len(cc)))
        if label=='full':
            match=qq.merge(dd,on='quarter',validate='one_to_one')
            err=float(np.max(np.abs(match.disagreement_mean_bp-match.forecast_disagreement_raw_bp)))
            if err>config['reference_absolute_tolerance_bp']:raise ValueError('Original disagreement reproduction failed')
            validation['original_disagreement_max_error_bp']=err
    direct_acc=original_acc.assign(se=scale**2*(np.log(original_acc.target_level_usdcny)-original_acc.forecast_log)**2).groupby('quarter').se.mean().pow(.5).reset_index().merge(ad,on='quarter',validate='one_to_one')
    err=float(np.max(np.abs(direct_acc.se-direct_acc.rmse_raw_bp)))
    if err>config['reference_absolute_tolerance_bp']:raise ValueError('Original raw accuracy reproduction failed')
    validation['original_raw_accuracy_max_error_bp']=err
    allcells=[];allquarters=[];sensitivity=[];details={};shared=load_module(ROOT/config['shared_accuracy_code'])
    # Existing accuracy adjustment re-run only in an isolated diagnostic output destination.
    for basis in ['current','inherited']:
        obs,cells=cells_from_rows(data=common,basis=basis,scale=scale);q=quarters_from_cells(cells=cells);q['forecast_basis']=basis
        validation[basis]=validate_algebra(cells,q,obs,config['identity_absolute_tolerance_bp2'])
        controls=config['accuracy_adjusted_bridge'];target=out/('accuracy_adjustment_'+basis);target.mkdir(exist_ok=True)
        ac=shared.summarize_rmse(data=obs,groups=controls['aggregation'])
        fe,diag=shared.adjust_rmse(cells=ac,display=controls['display'],controls=controls['controls'],model='quarter',output=target,tolerance=config['reference_absolute_tolerance_bp'])
        q=q.merge(fe,on='quarter',validate='one_to_one');details[basis]={'existing_accuracy_adjustment':diag}
        for metric in ['disagreement_mean_bp','mean_cell_rmse_bp','sqrt_mean_mse_bp','pooled_row_rmse_bp','rmse_fe_bp','dispersion_variance_bp2','common_squared_error_bp2','mse_bp2']:
            correlations.append(correlation_record(quarter=q,metric=metric,sample='common',basis=basis,rows=len(common),cells=len(cells)))
            for period in q.quarter:
                z=q[q.quarter!=period]
                sensitivity.append({'forecast_basis':basis,'scope':'omit_quarter','omitted':period,'metric':metric,'pearson_r':z[metric].corr(z.volatility_bp),'quarters':len(z)})
            for year in q.quarter.str[:4].unique():
                z=q[~q.quarter.str.startswith(year)]
                sensitivity.append({'forecast_basis':basis,'scope':'omit_year','omitted':year,'metric':metric,'pearson_r':z[metric].corr(z.volatility_bp),'quarters':len(z)})
        for h,cs in cells.groupby('horizon_month_21d'):
            qs=quarters_from_cells(cells=cs)
            for metric in ['disagreement_mean_bp','mean_cell_rmse_bp','sqrt_mean_mse_bp']:
                sensitivity.append({'forecast_basis':basis,'scope':'within_horizon','omitted':str(h),'metric':metric,'pearson_r':qs[metric].corr(qs.volatility_bp),'quarters':len(qs)})
        slopes={m:float(np.mean((q.volatility_bp-q.volatility_bp.mean())*(q[m]-q[m].mean()))/np.var(q.volatility_bp)*10)
                for m in ['dispersion_variance_bp2','common_squared_error_bp2','mse_bp2']}
        if abs(slopes['mse_bp2']-slopes['dispersion_variance_bp2']-slopes['common_squared_error_bp2'])>config['identity_absolute_tolerance_bp2']:raise ValueError('Covariance decomposition failed')
        details[basis].update(slopes_bp2_per_10bp_volatility=slopes,mean_dispersion_share=float(q.dispersion_variance_bp2.mean()/q.mse_bp2.mean()),
                              mean_common_share=float(q.common_squared_error_bp2.mean()/q.mse_bp2.mean()),
                              row_weighted_common_share=float(q.row_weighted_common_squared_error_bp2.mean()/q.row_weighted_mse_bp2.mean()))
        allcells.append(cells);allquarters.append(q)
        if basis=='current':
            retained=obs[KEY+['quarter','horizon_month_21d','forecast_log','forecast_log_lag1','target_fixing_date','target_level_usdcny','central_parity_usdcny','forecast_error_bp','squared_error_bp2','realized_future_change_bp','forecast_implied_change_bp','volatility_observation_bp']]
            retained.to_csv(out/'common_observations.csv.gz',index=False,compression='gzip')
            codebook(data=retained,name='common_observations',out=out)
    cells=pd.concat(allcells,ignore_index=True);q=pd.concat(allquarters,ignore_index=True)
    if cells.duplicated(['forecast_basis']+CELL).any() or q.duplicated(['forecast_basis','quarter']).any():raise ValueError('Nonunique output keys')
    cells.to_csv(out/'common_cells.csv',index=False);q.to_csv(out/'quarterly_diagnostics.csv',index=False)
    pd.DataFrame(correlations).to_csv(out/'correlations.csv',index=False);pd.concat(bridges).to_csv(out/'sample_bridge.csv',index=False)
    sensitivity=pd.DataFrame(sensitivity);sensitivity.to_csv(out/'sensitivities.csv',index=False)
    codebook(data=cells,name='common_cells',out=out);codebook(data=q,name='quarterly_diagnostics',out=out)
    current=q[q.forecast_basis=='current'];seventeen=current[current.quarter.str.startswith('2017')]
    summary={'spec_id':config['spec_id'],'sample':{'rows':len(common),'cells':int((cells.forecast_basis=='current').sum()),'quarters':len(current),'institutions':common.company.nunique(),'targets':common.target_id.nunique(),
              'date_min':str(common.date.min().date()),'date_max':str(common.date.max().date()),'recovered_lags_in_common_rows':int(common.lag_recovered_from_warmup.sum()),
              'original_accuracy_rows':len(original_acc),'original_disagreement_usable_rows':int(p.is_original_disagreement_usable.sum()),'common_excludes_original_accuracy_rows':len(original_acc)-len(common)},
             'correlations':correlations,'decomposition':details,
             'year_2017':{'fraction_quarter_mean_common_squared_error':float(seventeen.common_squared_error_bp2.sum()/current.common_squared_error_bp2.sum()),
                          'mean_forecast_implied_change_bp':float(seventeen.forecast_implied_change_bp.mean()),'mean_realized_future_change_bp':float(seventeen.realized_future_change_bp.mean()),
                          'mean_common_signed_error_bp':float(seventeen.common_signed_error_bp.mean())},
             'examples':current[current.quarter.isin(config['example_quarters'])].to_dict(orient='records'),
             'unmatched_target_fixing_dates':sorted(p.loc[p.base_eligible&p.target_realization_missing,'target_fixing_date'].dt.strftime('%Y-%m-%d').dropna().unique()),
             'limitations':['Accounting decomposition and descriptive associations only; not causal identification',
                 'Current fixing and realized target fixing are inherited active-panel benchmarks, not independently reconstructed raw vintages',
                 'Forecast times within a day cannot be ordered from daily observations',
                 'Leave-period-out diagnostics are sensitivity checks, not a request to exclude those periods',
                 'No horizon FE added to disagreement; existing accuracy WLS reused separately',
                 'Runtime is recorded but is not a resolved project dependency lock']}
    (out/'results.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
    after=protection(config)
    if before!=after:raise ValueError('Protected input or pre-existing result changed')
    validation.update(protected_files_unchanged=len(before),source_keys_join_one_to_one=True,source_keys_cover_eligible_scope=True,unmatched_outside_scope_rows=int(p.lag_join.ne('both').sum()),cell_keys_unique=True,
                      same_cells_and_rows_for_current_and_inherited=True,no_new_disagreement_fe=True,common_dates=common.date.nunique(),
                      original_accuracy_counts_match_saved=int(ad.observations.sum())==len(original_acc))
    if not validation['original_accuracy_counts_match_saved']:raise ValueError('Saved accuracy counts mismatch')
    (out/'validation.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2))
    authoritative=['results.json','common_cells.csv','quarterly_diagnostics.csv','correlations.csv','sensitivities.csv','sample_bridge.csv','sample_membership.csv.gz','common_observations.csv.gz','validation.json']
    runtime={'generated_at_utc':datetime.now(timezone.utc).isoformat(),'command':sys.argv,'python':sys.version,'python_executable':sys.executable,'platform':platform.platform(),
             'packages':{n:__import__(n).__version__ for n in ['numpy','pandas','scipy']},'effective_config':config,'inputs':inputs,
             'code_sha256':digest(Path(__file__)),'config_sha256':digest(config_path),'specification_sha256':digest(BASE/'docs/specification.md'),
             'environment_lock':'not available; existing runtime used without installs','random_seed':None,'validation_path':'output/validation.json',
             'output_sha256':{name:digest(out/name) for name in authoritative}}
    (out/'runtime.json').write_text(json.dumps(runtime,ensure_ascii=False,indent=2))
    print(json.dumps({'sample':summary['sample'],'primary_correlations':[r for r in correlations if r['sample']=='common' and r['forecast_basis']=='current'],'decomposition':details['current'],'year_2017':summary['year_2017'],'validation':validation},ensure_ascii=False,indent=2))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--config',type=Path,default=BASE/'config/diagnostics.json');args=ap.parse_args();run(args.config.resolve())
