from pathlib import Path
import pandas as pd, json, hashlib, math
root=Path(__file__).resolve().parents[2]
record=root/'report/output/presentation_master/part4_states'
record.mkdir(parents=True,exist_ok=True)
modules={'Trend20':'Replica of Issac‘s 2.5——Prediction influenced by market return','FD20':'Replica of Issac‘s 2.5——Prediction influenced by net FD change ','Volatility':'Replica of Issac‘s 2.5——Prediction influenced by volatility'}
metrics=[('Revision Frequency','revision_frequency','revision_frequency','Revision frequency'),('Revision Size','revision_size','revision_size_fe_bp','Absolute revision size'),('Forecast Accuracy','forecast_accuracy','rmse_fe_bp','Forecast error (RMSE)'),('Forecast Disagreement','forecast_disagreement','forecast_disagreement_fe_bp','Forecast disagreement')]
hashes={}; correlations=[]; charts=[]
def read(rel):
 p=root/rel; hashes[str(rel)]=hashlib.sha256(p.read_bytes()).hexdigest(); return pd.read_csv(p)
for folder,stem,y,label in metrics:
 row={'metric':label,'values':{},'quarters':{}}
 for indicator,module in modules.items():
  rel=Path(module)/folder/'output'/f'{stem}_across_quarters_h252.csv'
  df=read(rel); x=('lagged_fx_volatility_20d_mean_bp' if stem=='forecast_disagreement' else 'volatility_bp') if indicator=='Volatility' else 'indicator_mean_bp'
  valid=df[[x,y]].dropna(); row['values'][indicator]=float(valid[x].corr(valid[y]));row['quarters'][indicator]=len(valid)
 correlations.append(row)
 rel=Path(modules['Volatility'])/folder/'output'/f'{stem}_by_horizon_volatility_h252.csv'
 df=read(rel); state='volatility_state_tminus1' if stem=='forecast_disagreement' else 'volatility_state'
 cy='revision_frequency_percent' if stem=='revision_frequency' else y
 ch={'metric':label,'source':str(rel),'y_column':cy,'categories':[str(i) for i in range(12,0,-1)],'series':[]}
 for key in ['low','mid','high']:
  d=df[df[state]==key].set_index('horizon_month_21d').reindex(range(12,0,-1))
  assert len(d)==12 and d[cy].notna().all(),(key,df[state].unique())
  ch['series'].append({'state':key,'values':d[cy].tolist(),'observations':d['observations'].tolist() if 'observations' in d else None})
 assert not any('ci_' in c or 'lower' in c or 'upper' in c for c in df.columns)
 charts.append(ch)
expected=[[-.167,-.043,-.111],[.124,-.318,.679],[-.149,-.142,-.048],[.309,-.267,.678]]
assert [[round(row['values'][i],3) for i in modules] for row in correlations]==expected
assert all(a>b for a,b in zip(charts[1]['series'][2]['values'],charts[1]['series'][0]['values']))
for rel in ['reference/State-Dependent Forecasting in Volatile Times - Baley, Turen and Bordini (2026-02).pdf','docs/state_replication_handoff.md']+[v+'/config/state_replication.json' for k,v in modules.items() if k!='Volatility']:
 hashes[rel]=hashlib.sha256((root/rel).read_bytes()).hexdigest()
audit={'correlations':correlations,'charts':charts,'source_sha256':hashes,'models_refitted':False,'confidence_intervals_available_for_four_horizon_metrics':False,'correlations_are_descriptive':True,'common_sample_imposed':False}
(record/'source_check.json').write_text(json.dumps(audit,indent=2)+'\n')
cfg={'master_registry':'report/config/presentation_master.json','font_family':'Helvetica Neue','record_directory':'report/output/presentation_master/part4_states','build_directory':'tmp/fd_part4_states_v1','source_audit':'report/output/presentation_master/part4_states/source_check.json','titles':['Part 4: Potential State Indicators for Forecasting','State Dependence in Inflation Forecasting','Our Empirical Approach','Quarterly Evidence across Three Indicators','Horizon Evidence: Revision Behavior','Horizon Evidence: Forecast Outcomes','What Have We Learned?']}
(root/'report/config/part4_state_slides.json').write_text(json.dumps(cfg,indent=2)+'\n')
print(json.dumps({'correlations':correlations,'charts':len(charts),'source_files':len(hashes)},indent=2))
