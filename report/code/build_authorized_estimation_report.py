#!/usr/bin/env python3
"""Generate the current two-version report from saved external estimates."""
import argparse
from datetime import datetime,timezone
import hashlib,json,platform,sys
from pathlib import Path
import numpy as np
import pandas as pd
PROJECT=Path(__file__).resolve().parents[2]
CONFIG=PROJECT/'report/config/authorized_estimation_report.json'
def digest(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--config',type=Path,default=CONFIG);args=parser.parse_args();c=json.loads(args.config.read_text());root=Path(c['source_authorized_estimation']);consensus=Path(c['source_consensus_alignment']);cleanpath=PROJECT/c['source_cleaned_metadata'];recordpath=root/'run_record.json';record=json.loads(recordpath.read_text());clean=json.loads(cleanpath.read_text());assert record['actual_external_models_rerun']==6 and all(clean['validation'].values())
 inputs={'run_record':recordpath,'current_results_metadata':root/'current_results_metadata.json','cleaned_metadata':cleanpath,'consensus_metadata':consensus/'consensus_alignment_metadata.json'};lines=['# 修正 Z 后的项目估计报告','',f"更新于 {datetime.now(timezone.utc).isoformat()}。",'', '三个外部 Baseline 已分别使用有缺口版和样本内残差填补版 Z 重跑。下表和正文数字从保存结果读取。主项目现有回归保持原样。','', '样本为 2016Q1–2021Q4 风险集，期限不超过 252 fixing days。固定效应包括机构、观察季度和期限；不含 target fixed effect。使用 fixing 日期聚类的 CR1 推断。','', '## 样本量','', '| 数据版本 | 分析 | 实际行数 | 日期聚类数 |','|---|---|---:|---:|'];tables=[]
 labels={'revision_probability':'调整概率','signed_revision':'有调整时的有符号幅度','absolute_revision_size':'有调整时的绝对幅度'}
 for version,label in [('with_gaps','有缺口版'),('in_sample_filled','样本内残差填补版')]:
  for model,model_label in labels.items():
   out=root/version/'baseline'/model;dp=out/'diagnostics.json';cp=out/'coefficients.csv';d=json.loads(dp.read_text());f=pd.read_csv(cp);assert np.isfinite(f.select_dtypes('number').to_numpy()).all();inputs[f'{version}_{model}_diagnostics']=dp;inputs[f'{version}_{model}_coefficients']=cp
   lines.append(f"| {label} | {model_label} | {d['observations']:,} | {d['fixing_date_clusters']:,} |")
   table=['',f'## {label}：{model_label}','','| 变量 | 系数 | 聚类标准误 | p 值 |','|---|---:|---:|---:|']
   for r in f.itertuples(index=False):table.append(f'| {r.term} | {r.estimate:.6g} | {r.clustered_standard_error:.6g} | {r.p_value:.4g} |')
   tables+=table
 lines+=tables
 ca=json.loads(inputs['consensus_metadata'].read_text());lines+=['','## Consensus Alignment','',f"Consensus Alignment 指机构预测相对其他机构平均预测的调整。现有结果有 {ca['sample']['rows_complete_gap']:,} 行；向下调整 {ca['sample']['downward_revisions']:,} 次，向上调整 {ca['sample']['upward_revisions']:,} 次。它不使用 Z，本次保留已有估计。",'', '| 方向 | 季度系数范围 | 期限 × 波动状态系数范围 |','|---|---:|---:|']
 for direction,label in [('downward','向下'),('upward','向上')]:
  qp=consensus/f'consensus_{direction}_effect_across_quarters_h252.csv';hp=consensus/f'consensus_gap_effect_{direction}_by_horizon_volatility_h252.csv';q=pd.read_csv(qp);h=pd.read_csv(hp);inputs[f'consensus_{direction}_quarter']=qp;inputs[f'consensus_{direction}_horizon']=hp;lines.append(f"| {label} | {q.beta.min():.6g} 至 {q.beta.max():.6g} | {h.beta.min():.6g} 至 {h.beta.max():.6g} |")
 lines+=['','## 解释限制','','两版分别使用原有完整观测条件。填补版新增观测会改变样本；训练期填补使用事后信息。Baseline 沿用自己的修订定义，Two-Part 使用其独立分类，不能混作同一估计。','', 'FD 可用性随季度变化。日频资料无法确定同一天内的先后顺序。这些是条件关联，不能解释为因果效应。','', f"规范清洗层有 {clean['tables']['forecast_observation_fact_h252']['rows']:,} 行。它是已处理来源的预测观测快照，不是缺失的上游篮子原始资料重建。",'', '当前外部审计索引：`'+str(root/'results_CN.md')+'`。','当前 Two-Part 索引：`'+str(PROJECT/'Two-Part Process Validation/output/fd_version_reruns/results_CN.md')+'`。']
 out=PROJECT/c['output'];out.parent.mkdir(parents=True,exist_ok=True);out.write_text('\n'.join(lines)+'\n');m={'generated_at_utc':datetime.now(timezone.utc).isoformat(),'command':[sys.executable,str(Path(__file__)), '--config',str(args.config)],'input_paths':{k:str(v) for k,v in inputs.items()},'input_sha256':{k:digest(v) for k,v in inputs.items()},'code_sha256':digest(Path(__file__)),'config_sha256':digest(args.config),'output_sha256':digest(out),'runtime':{'python':sys.version,'pandas':pd.__version__,'numpy':np.__version__,'platform':platform.platform()},'validation':{'six_external_models_completed':True,'coefficients_finite':True,'canonical_cleaned_valid':True},'estimation_rerun_by_report':False}
 out.with_name('authorized_estimation_report_metadata.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n');print({'report':str(out)})
if __name__=='__main__':main()
