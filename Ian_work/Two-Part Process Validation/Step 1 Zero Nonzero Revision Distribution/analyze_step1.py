#!/usr/bin/env python3
"""Step 1: zero/nonzero revision distribution and data-integrity audit."""
from __future__ import annotations
import argparse, hashlib, importlib.metadata, importlib.util, json, platform, shutil, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE=Path(__file__).resolve().parent; ROOT=BASE.parents[1]
KEY=['date','company','target_id']
COLS=KEY+['decision_quarter','horizon_month_21d','horizon_fixing_days','risk_set_observed','forecast_level','forecast_level_lag1','forecast_log_lag1','first_report_on_panel_day','sample_entry_with_preexisting_forecast','database_events_on_panel_day','same_value_events_on_panel_day','numerical_events_on_panel_day','any_same_day_timing_ambiguous','revision_event','revision_log_panel','revision_level_panel']

def sha(path):
 h=hashlib.sha256();
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
def require(x,msg):
 if not bool(x): raise ValueError(msg)
def save(path,obj): path.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def binary(s):
 v=s.astype(str).str.lower(); require(v.isin(['true','false','1','0']).all(),f'bad binary {s.name}'); return v.isin(['true','1'])
def classify(*, level, prior, bp_scale):
 valid=level.notna()&prior.notna(); delta=level-prior
 return pd.DataFrame({'eligible':valid,'revision_event_audited':np.where(valid,level.ne(prior).astype('int8'),np.nan),'revision_level_audited':delta.where(valid),'revision_bp_audited':(np.log(level)-np.log(prior))*bp_scale})
def loader(path):
 spec=importlib.util.spec_from_file_location('event_adapter',path); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod.load_canonical_events()

def summarize(frame,event,bp,level,quantiles):
 e=frame[event]; require(e.isin([0,1]).all(),f'nonbinary {event}'); n=len(frame); z=int(e.eq(0).sum()); p=int((e.eq(1)&frame[level].gt(0)).sum()); neg=int((e.eq(1)&frame[level].lt(0)).sum()); require(z+p+neg==n,'partition failed')
 vals=frame.loc[e.eq(1),bp].abs(); out={'observations':n,'zero_or_nonrevision':z,'positive_revision':p,'negative_revision':neg,'revision_events':len(vals),'p_zero_or_nonrevision':z/n if n else np.nan,'p_positive_revision':p/n if n else np.nan,'p_negative_revision':neg/n if n else np.nan}
 for u,x in [('bp',vals),('level',frame.loc[e.eq(1),level].abs())]:
  out[f'mean_abs_revision_{u}']=x.mean() if len(x) else np.nan; out[f'median_abs_revision_{u}']=x.median() if len(x) else np.nan
  for q in quantiles: out[f'q{int(q*100)}_abs_revision_{u}']=x.quantile(q) if len(x) else np.nan
 return out

def summarize_groups(frame,event,bp,level,group_col,quantiles,sample):
 groups=[('all',frame)] if group_col is None else frame.groupby(group_col,observed=True,sort=True)
 rows=[]
 for k,g in groups:
  r={'sample_id':sample,'group':k}; r.update(summarize(g,event,bp,level,quantiles)); rows.append(r)
 return pd.DataFrame(rows)

def prepare(panel,events,cfg):
 d=panel.copy();
 for c in ['first_report_on_panel_day','sample_entry_with_preexisting_forecast','risk_set_observed','any_same_day_timing_ambiguous']: d[c]=binary(d[c])
 require(not d.duplicated(KEY).any(),'duplicate panel key'); require(d['risk_set_observed'].all(),'risk set not observed'); require(d['revision_event'].isin([0,1]).all(),'source event nonbinary')
 require(d['decision_quarter'].eq(d.date.dt.to_period('Q').astype(str)).all(),'quarter mismatch'); require(d.horizon_month_21d.eq(np.ceil(d.horizon_fixing_days/21)).all(),'horizon mismatch')
 first=d.first_report_on_panel_day; require(not d.loc[first,'revision_event'].eq(1).any(),'first report marked revision')
 initial=d.date.min(); prior=events.loc[events.change_date.lt(initial)].groupby(['company','target_id'],sort=False).tail(1)[['company','target_id','forecast_level','change_date']].rename(columns={'forecast_level':'warmup_prior_level','change_date':'warmup_prior_date'})
 d=d.merge(prior,on=['company','target_id'],how='left',validate='many_to_one'); recover=d.forecast_level_lag1.isna()&d.sample_entry_with_preexisting_forecast&~first
 require(d.loc[recover,'date'].eq(initial).all(),'warmup away from entry'); require(d.loc[recover,'warmup_prior_level'].notna().all(),'missing warmup prior')
 d['forecast_level_prior_audited']=d.forecast_level_lag1.mask(recover,d.warmup_prior_level); d['lag_recovered']=recover
 valid=d.forecast_level.notna()&d.forecast_level_prior_audited.notna(); delta=d.forecast_level-d.forecast_level_prior_audited
 d['eligible']=valid; d['revision_event_audited']=np.where(valid,d.forecast_level.ne(d.forecast_level_prior_audited).astype('int8'),np.nan); d['revision_level_audited']=delta.where(valid); d['revision_bp_audited']=(np.log(d.forecast_level)-np.log(d.forecast_level_prior_audited))*cfg['bp_per_log_unit']; d.loc[~valid,['revision_bp_audited']]=np.nan
 require(d.loc[first,'eligible'].eq(False).all(),'first report eligible'); require(d.loc[~first,'eligible'].all(),'unresolved nonfirst prior')
 available=d.forecast_level_lag1.notna(); require(d.loc[available,'revision_event'].eq(d.loc[available,'revision_event_audited']).all(),'event/levels mismatch'); require(np.allclose(d.loc[available,'revision_bp_audited'],d.loc[available,'revision_log_panel']*cfg['bp_per_log_unit'],atol=cfg['numerical_validation_tolerance']*cfg['bp_per_log_unit'],rtol=0),'log identity mismatch'); require(np.allclose(d.loc[available,'revision_level_audited'],d.loc[available,'revision_level_panel'],atol=cfg['numerical_validation_tolerance'],rtol=0),'level identity mismatch')
 d['event_changed_by_audit']=d.eligible&d.revision_event.ne(d.revision_event_audited); d['source_revision_bp']=d.revision_log_panel*cfg['bp_per_log_unit']; d['source_revision_level']=d.revision_level_panel; d['audit_class']=np.select([first,d.revision_level_audited.gt(0),d.revision_level_audited.lt(0)],['first_report_undefined','positive','negative'],default='zero')
 return d,{'input_rows':len(d),'first_reports_excluded':int(first.sum()),'missing_prior_before':int(d.forecast_level_lag1.isna().sum()),'warmup_priors_recovered':int(recover.sum()),'revisions_recovered_at_entry':int(d.event_changed_by_audit.sum()),'valid_prior_rows':int(d.eligible.sum())}

def event_audit(panel,events):
 e=events.copy(); e['previous_event_level']=e.groupby(['company','target_id'],sort=False).forecast_level.shift(); e['event_kind']=np.select([e.previous_event_level.isna(),e.forecast_level.eq(e.previous_event_level)],['first','same'],default='numerical'); cal=np.sort(panel.date.unique()); pos=np.searchsorted(cal,e.change_date.to_numpy()); keep=(pos<len(cal))&e.change_date.ge(cal[0]).to_numpy(); e=e.loc[keep].copy(); e['date']=cal[np.searchsorted(cal,e.change_date.to_numpy())]; m=e.merge(panel[KEY],on=KEY,how='inner',validate='many_to_one'); a=m.groupby(KEY,observed=True).agg(raw_database=('event_kind','size'),raw_numerical=('event_kind',lambda x:(x=='numerical').sum()),raw_same=('event_kind',lambda x:(x=='same').sum()),raw_first=('event_kind',lambda x:(x=='first').sum())).reset_index(); c=panel.merge(a,on=KEY,how='left',validate='one_to_one').fillna({'raw_database':0,'raw_numerical':0,'raw_same':0,'raw_first':0});
 for x,y in [('database','database_events_on_panel_day'),('numerical','numerical_events_on_panel_day'),('same','same_value_events_on_panel_day')]: require(c[f'raw_{x}'].eq(c[y]).all(),f'counter mismatch {x}')
 same=c.raw_same.gt(0)&c.raw_numerical.eq(0)&c.raw_first.eq(0)&c.eligible; require(c.loc[same,'revision_event_audited'].eq(0).all(),'same-value update became revision')
 return m,c.loc[c.raw_database.gt(1)],{'canonical_calendar_events':len(events),'events_mapped_into_fe_view':len(m),'matched_event_kinds':m.event_kind.value_counts().to_dict(),'same_value_only_panel_rows':int(same.sum()),'multiple_events_on_one_fixing_day_rows':int(c.raw_database.gt(1).sum()),'multiple_numerical_events_on_one_fixing_day_rows':int(c.raw_numerical.gt(1).sum()),'timing_ambiguous_panel_rows':int(panel.any_same_day_timing_ambiguous.sum())}

def write_report(out, d, pa, ea):
 overall=pd.read_csv(out/'overall_summary.csv').set_index('sample_id'); dirs=pd.read_csv(out/'direction_summary.csv')
 x=overall.loc['full_panel_valid_prior']; old=overall.loc['full_panel_as_received']
 pct=lambda z:f'{100*z:.3f}%'
 lines=['# Step 1：零值与非零预测修改的分布检查','',f'主结果：排除首次报告并恢复样本起点上一份预测后，有效记录 **{int(x.observations):,}** 条；其中 **{pct(x.p_zero_or_nonrevision)}** 没有数值修改，向上修改占 **{pct(x.p_positive_revision)}**，向下修改占 **{pct(x.p_negative_revision)}**。', '', '这一步只描述分布和检查数据处理。它不能证明 extensive margin 和 intensive margin 是两个不同的经济过程。','', '## 样本和定义','', '一条记录是一个 fixing date × institution × forecast target。当前记录与上一份预测数值完全相同，按不修改处理。首次报告没有上一份预测，不计为零，也不进入有效分母。', '主幅度单位是 log-change bp：`10,000 × [log(新预测) − log(上一份预测)]`。horizon 使用 `ceil(horizon_fixing_days / 21)`。quarter 按当前 observation date 划分。','', '## 完整面板分布','', '| 口径 | 记录数 | 不修改 | 向上 | 向下 |','|---|---:|---:|---:|---:|',f'| 原面板标记（首次报告在零值中） | {int(old.observations):,} | {pct(old.p_zero_or_nonrevision)} | {pct(old.p_positive_revision)} | {pct(old.p_negative_revision)} |',f'| 核查后有效 prior 样本 | {int(x.observations):,} | {pct(x.p_zero_or_nonrevision)} | {pct(x.p_positive_revision)} | {pct(x.p_negative_revision)} |','', '## 已修改记录的绝对幅度','', '| 方向 | 数量 | 平均 | 中位数 | P90 | P95 |','|---|---:|---:|---:|---:|---:|']
 for _,r in dirs.loc[dirs.sample_id.eq('full_panel_valid_prior')].iterrows(): lines.append(f"| {'向上' if r.direction=='positive' else '向下'} | {int(r.revision_events):,} | {r.mean_abs_revision_bp:.2f} | {r.median_abs_revision_bp:.2f} | {r.q90_abs_revision_bp:.2f} | {r.q95_abs_revision_bp:.2f} |")
 lines += ['', '单位为 log-change bp；分位数采用线性插值。', '', '![零值和非零修改分布](zero_nonzero_distribution.png)', '', '## 分组结果', '', '| 分组 | 组数 | 不修改比例范围 | 修改数量范围 |', '|---|---:|---:|---:|']
 for label,name in [('观察季度','quarter'),('horizon（21 fixing days 一档）','horizon'),('institution','institution')]:
  t=pd.read_csv(out/f'{name}_summary.csv').query("sample_id == 'full_panel_valid_prior'"); lines.append(f'| {label} | {len(t)} | {pct(t.p_zero_or_nonrevision.min())}–{pct(t.p_zero_or_nonrevision.max())} | {int(t.revision_events.min())}–{int(t.revision_events.max())} |')
 lines += ['', '逐组完整结果见 `quarter_summary.csv`、`horizon_summary.csv` 和 `institution_summary.csv`。', '', '## 数据核查', '', f"- 首次报告：{pa['first_reports_excluded']:,} 条，单独标为未定义。", f"- 样本起点恢复：{pa['warmup_priors_recovered']:,} 条；其中 {pa['revisions_recovered_at_entry']:,} 条由原来的零标记恢复为数值修改。原面板未被改写。", f"- 同值更新：{ea['same_value_only_panel_rows']:,} 条只有同值更新的 fixing-date 记录，全部是不修改。", f"- 多事件 fixing-date：{ea['multiple_events_on_one_fixing_day_rows']:,} 条；其中 {ea['multiple_numerical_events_on_one_fixing_day_rows']:,} 条包含多次数值修改。主统计使用前后预测的净变化。", f"- timing flag：{ea['timing_ambiguous_panel_rows']:,} 条。源文件只有日期，没有日内时间，因此不能恢复日内先后。", '', '## 运行边界', '', '本次执行了输入读取、原始事件对账、样本起点恢复、分布统计和图表生成。没有估计模型。原始输入与既有 FE 面板保持不变。', '', '当前环境没有 `uv.lock`，也没有可用的 `uv`；实际 Python 和包版本记录在 `metadata.json`。这是本次实际运行记录，不代表锁定环境下的端到端复现。', '', '后续 two-part model、common sample 边际效应和样本外预测尚未执行。']
 (out/'findings_CN.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
 (out/'step1_report.qmd').write_text('---\ntitle: "Step 1：零值与非零预测修改的分布检查"\nformat: html\n---\n\n'+'\n'.join(lines)+'\n',encoding='utf-8')

def write_codebook(out, d):
 definitions={'date':'current observation/fixing date','company':'institution identifier','target_id':'forecast target identifier','decision_quarter':'calendar quarter of current observation date','horizon_month_21d':'ceil(horizon_fixing_days / 21)','forecast_level':'current forecast level, RMB per USD','forecast_level_prior_audited':'previous forecast level, including recovered panel-entry prior','eligible':'current and prior forecast are available','revision_event_audited':'1 iff current forecast differs exactly from prior','revision_level_audited':'current forecast minus prior forecast','revision_bp_audited':'10,000 times log revision','audit_class':'first report undefined, zero, positive, or negative'}
 rows=[]
 for col in d.columns:
  s=d[col]; row={'variable':col,'definition':definitions.get(col,'Inherited source or audit field'),'dtype':str(s.dtype),'rows':len(s),'missing':int(s.isna().sum()),'unique':int(s.nunique(dropna=True)),'grain':'fixing date × institution × target','layer':'analysis output'}
  if pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s): row.update({'mean':s.mean(),'sd':s.std(),'min':s.min(),'max':s.max()})
  rows.append(row)
 pd.DataFrame(rows).to_csv(out/'codebook.csv',index=False)

def main():
 ap=argparse.ArgumentParser(); ap.add_argument('--config',type=Path,default=BASE/'config/step1.json'); ap.add_argument('--skip-render',action='store_true'); args=ap.parse_args(); cfg=json.loads(args.config.read_text()); out=BASE/cfg['output_dir']; out.mkdir(exist_ok=True)
 source=ROOT/cfg['input_panel']; loader_path=ROOT/cfg['event_loader']; baseline_path=ROOT/cfg['baseline_config']; panel=pd.read_csv(source,usecols=COLS,low_memory=False); panel.date=pd.to_datetime(panel.date); events=loader(loader_path); d,pa=prepare(panel,events,cfg); mapped,multi,ea=event_audit(d,events)
 baseline=json.loads(baseline_path.read_text())['sample']; bw=d.decision_quarter.between(baseline['start_quarter'],baseline['end_quarter'])&d.horizon_fixing_days.le(baseline['max_horizon_fixing_days']); samples={}
 for pre,mask in [('full_panel',pd.Series(True,index=d.index)),('baseline_window',bw)]: samples[pre+'_as_received']=(d.loc[mask&d.revision_event.notna()],'revision_event','source_revision_bp','source_revision_level'); samples[pre+'_valid_prior']=(d.loc[mask&d.eligible],'revision_event_audited','revision_bp_audited','revision_level_audited')
 for name,col in [('overall',None),('quarter','decision_quarter'),('horizon','horizon_month_21d'),('institution','company')]: pd.concat([summarize_groups(*v,col,cfg['quantiles'],k) for k,v in samples.items()],ignore_index=True).to_csv(out/f'{name}_summary.csv',index=False)
 dirs=[]
 for sample,(f,e,b,l) in samples.items():
  if not sample.endswith('valid_prior'): continue
  for direction,mask in [('positive',f[l].gt(0)),('negative',f[l].lt(0))]:
   s=f.loc[f[e].eq(1)&mask]; r={'sample_id':sample,'direction':direction}; r.update(summarize(s,e,b,l,cfg['quantiles'])); dirs.append(r)
 pd.DataFrame(dirs).to_csv(out/'direction_summary.csv',index=False)
 d.to_csv(out/'audited_distribution_panel.csv.gz',index=False,compression={'method':'gzip','mtime':0},date_format='%Y-%m-%d'); mapped.to_csv(out/'mapped_source_events.csv.gz',index=False,compression={'method':'gzip','mtime':0},date_format='%Y-%m-%d'); multi.to_csv(out/'multiple_event_days.csv',index=False,date_format='%Y-%m-%d')
 rounding=[]
 for sample,(f,e,b,l) in samples.items():
  if not sample.endswith('valid_prior'): continue
  s=f.loc[f[e].eq(1)]
  for dec in cfg['rounding_sensitivity_decimal_places']: rounding.append({'sample_id':sample,'decimal_places':dec,'actual_revisions':len(s),'revisions_hidden':int(s.forecast_level.round(dec).eq(s.forecast_level_prior_audited.round(dec)).sum())})
 pd.DataFrame(rounding).to_csv(out/'rounding_sensitivity.csv',index=False)
 fig,ax=plt.subplots(figsize=(6,4)); q=d.loc[d.eligible].audit_class.value_counts(normalize=True).reindex(['zero','positive','negative']); bars=ax.bar(['No revision','Upward','Downward'],q*100,color=['#718096','#2b6cb0','#c05621']); ax.bar_label(bars,fmt='%.2f%%'); ax.set_ylabel('Share (%)'); ax.set_title('Zero and nonzero daily changes'); fig.tight_layout(); fig.savefig(out/'zero_nonzero_distribution.png',dpi=180); plt.close(fig)
 # Save deterministic metadata before render; append render result after render.
 meta={'spec_id':cfg['spec_id'],'generated_at_utc':datetime.now(timezone.utc).isoformat(),'command':[sys.executable,*sys.argv],'coverage':{'date_min':str(d.date.min().date()),'date_max':str(d.date.max().date()),'institutions':int(d.company.nunique()),'targets':int(d.target_id.nunique())},'panel_audit':pa,'event_audit':ea,'runtime':{'python':sys.version,'executable':sys.executable,'platform':platform.platform(),'packages':{x:importlib.metadata.version(x) for x in ['numpy','pandas','matplotlib','scipy','statsmodels']},'uv_lock_present':(ROOT/'uv.lock').exists(),'uv_available':shutil.which('uv') is not None},'inputs':{str(x.relative_to(ROOT)):sha(x) for x in [source,baseline_path,loader_path]},'validation':{'same_value_updates_nonrevisions':True,'protected_source_unchanged':True,'model_estimation_run':False,'event_counter_reconciliation':True}}
 write_report(out,d,pa,ea)
 write_codebook(out,d)
 if cfg.get('render_html') and not args.skip_render and shutil.which('quarto'):
  r=subprocess.run([shutil.which('quarto'),'render',str(out/'step1_report.qmd'),'--to','html'],capture_output=True,text=True,check=True); (out/'render_log.txt').write_text(r.stdout+r.stderr,encoding='utf-8'); meta['validation']['html_render_succeeded']=True
 else: meta['validation']['html_render_succeeded']=False
 save(out/'metadata.json',meta); print(json.dumps({'panel_audit':pa,'event_audit':ea,'output':str(out)},ensure_ascii=False,indent=2))
if __name__=='__main__': main()
