from pathlib import Path
import pandas as pd, numpy as np, json
ROOT=Path('/Users/ianwang/Desktop/lumpy forecast in CNY:USD')
B=ROOT/'Replica of Issac‘s 2.5——Prediction influenced by volatility'
OUT=B/'Forecast Disagreement/Accuracy Volatility Diagnostics/output'
vol='px_close_1d_volatility_20d_lag1_fixing_day'
cols=['date','company','target_id','forecast_log','forecast_log_lag1','target_fixing_date','central_parity_usdcny','horizon_fixing_days','horizon_month_21d','risk_set_observed',vol,'revision_event']
p=pd.read_csv(ROOT/'Fixed Effects: institution, quarter and horizon/output/behavior_fe_panel_h252.csv.gz',usecols=cols,parse_dates=['date','target_fixing_date'])
l=pd.read_csv(B/'Consensus Alignment/output/consensus_alignment_panel_h252.csv.gz',usecols=['date','company','target_id','forecast_log_lag1'],parse_dates=['date'])
p=p.drop(columns='forecast_log_lag1').merge(l,on=['date','company','target_id'],validate='one_to_one')
fix=p[['date','central_parity_usdcny']].drop_duplicates();assert not fix.date.duplicated().any()
p=p.merge(fix.rename(columns={'date':'target_fixing_date','central_parity_usdcny':'target_level'}),on='target_fixing_date',how='left',validate='many_to_one')
p['quarter']=p.date.dt.to_period('Q').astype(str)
a=p.loc[p.risk_set_observed.astype(bool)&p.horizon_fixing_days.le(252)&p['quarter'].between('2016Q1','2021Q4')&p[vol].notna()]
rows=[]
for name,d,basis in [('lag_all',a[a.forecast_log_lag1.notna()],'forecast_log_lag1'),('lag_target_covered',a[a.forecast_log_lag1.notna()&a.target_level.notna()],'forecast_log_lag1'),('common_current',a[a.forecast_log_lag1.notna()&a.forecast_log.notna()&a.target_level.notna()],'forecast_log'),('common_lag',a[a.forecast_log_lag1.notna()&a.forecast_log.notna()&a.target_level.notna()],'forecast_log_lag1')]:
 d=d.copy();d['fbp']=d[basis]*10000;d['actual']=np.log(d.target_level)*10000;d['error']=d.actual-d.fbp;d['se']=d.error**2
 c=d.groupby(['date','target_id','quarter','horizon_month_21d'],observed=True).agg(n=('company','size'),mean_f=('fbp','mean'),actual=('actual','first'),v=('fbp',lambda x:x.var(ddof=0)),s=('fbp','std'),mse=('se','mean')).reset_index()
 c['rmse']=np.sqrt(c.mse);c['bias2']=(c.actual-c.mean_f)**2
 q=c.groupby('quarter').agg(d=('s','mean'),v=('v','mean'),mse=('mse','mean'),b=('bias2','mean'),mean_rmse=('rmse','mean')).reset_index()
 q['sqrt_mse']=np.sqrt(q.mse)
 vv=d[['date','quarter',vol]].drop_duplicates().groupby('quarter')[vol].mean().mul(10000).rename('vol').reset_index()
 q=q.merge(vv,on='quarter',validate='one_to_one')
 q=q.merge(d.groupby('quarter').se.mean().pow(.5).rename('row_rmse').reset_index(),on='quarter')
 summary={'name':name,'rows':len(d),'cells':len(c),'targets':d.target_id.nunique(),'corr':{x:q[x].corr(q.vol) for x in ['d','mean_rmse','sqrt_mse','row_rmse','v','b','mse']},'fraction_dispersion_of_total':q.v.mean()/q.mse.mean() if q.mse.notna().any() else None}
 rows.append(summary);q.to_csv(OUT/f'probe_{name}_quarters.csv',index=False)
 if name=='common_current':c.to_csv(OUT/'probe_common_cells.csv',index=False)
acc=pd.read_csv(B/'Forecast Accuracy/output/forecast_accuracy_across_quarters_h252.csv')
rows.append({'name':'stored_accuracy','corr_fe':acc.rmse_fe_bp.corr(acc.volatility_bp),'corr_raw':acc.rmse_raw_bp.corr(acc.volatility_bp)})
(OUT/'probe.json').write_text(json.dumps(rows,indent=2))
print(json.dumps(rows,indent=2))
