#!/usr/bin/env python3
"""Generate reusable figures and a Quarto source from verified canonical results."""
import json, platform, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from run_diagnostics import BASE, ROOT, digest

OUT=BASE/'output'
FONT=FontProperties(fname='/System/Library/Fonts/STHeiti Medium.ttc')
plt.rcParams.update({'font.family':FONT.get_name(),'axes.unicode_minus':False,'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'savefig.bbox':'tight','pdf.fonttype':42})
BLUE='#2878A0';ORANGE='#DA8A24';INK='#253746'

def table(headers,rows):
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |',*['| '+' | '.join(str(v) for v in row)+' |' for row in rows]])

def load():
    runtime=json.loads((OUT/'runtime.json').read_text());check=json.loads((OUT/'independent_validation.json').read_text())
    if check['status']!='passed' or check['runtime_sha256']!=digest(OUT/'runtime.json') or check['verifier_sha256']!=digest(BASE/'code/verify_diagnostics.py'):raise ValueError('Independent validation is missing or stale')
    for name,expected in runtime['output_sha256'].items():
        if digest(OUT/name)!=expected:raise ValueError(f'Stale result: {name}')
    for record in runtime['inputs'].values():
        if digest(ROOT/record['path'])!=record['sha256']:raise ValueError('Input changed since analysis')
    for name,key in [('code/run_diagnostics.py','code_sha256'),('config/diagnostics.json','config_sha256'),('docs/specification.md','specification_sha256')]:
        if digest(BASE/name)!=runtime[key]:raise ValueError('Analysis specification or implementation changed')
    return json.loads((OUT/'results.json').read_text()),pd.read_csv(OUT/'quarterly_diagnostics.csv'),pd.read_csv(OUT/'sensitivities.csv'),runtime,check

def figures(q):
    ex=q.set_index('quarter').loc[['2017Q2','2018Q3']];x=np.arange(2);width=.32
    fig,axes=plt.subplots(1,2,figsize=(11.6,4.6),gridspec_kw={'width_ratios':[1.12,1]},layout='constrained')
    ax=axes[0]
    for offset,key,color,label in [(-width/2,'disagreement_mean_bp',BLUE,'分歧：机构之间相差多少'),(width/2,'mean_cell_rmse_bp',ORANGE,'误差：预测离实际多远')]:
        bars=ax.bar(x+offset,ex[key],width,color=color,label=label)
        ax.bar_label(bars,labels=[f'{v:.0f}' for v in ex[key]],padding=4,fontsize=12)
    ax.set_xticks(x,[f'{p}\n波动率 {v:.1f} bp' for p,v in zip(ex.index,ex.volatility_bp)])
    ax.set_ylim(0,ex[['mean_cell_rmse_bp','disagreement_mean_bp']].max().max()*1.32);ax.set_ylabel('对数基点（bp）');ax.set_title('分歧更大，误差却更小',loc='left',fontweight='bold',pad=12)
    ax.legend(loc='upper left',frameon=False,fontsize=10);ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True)
    ax=axes[1]
    bottom=np.zeros(2)
    for key,color,label in [('dispersion_variance_bp2',BLUE,'机构分歧部分'),('common_squared_error_bp2',ORANGE,'平均预测偏离实际部分')]:
        vals=ex[key].to_numpy()/10000;ax.bar(x,vals,.56,bottom=bottom,color=color,label=label)
        for i,(v,b) in enumerate(zip(vals,bottom)):ax.text(i,b+v/2,f'{v:.1f}',ha='center',va='center',color='white',fontsize=12)
        bottom+=vals
    ax.set_xticks(x,ex.index);ax.set_ylim(0,bottom.max()*1.30);ax.set_ylabel('平均平方误差（万 bp²）');ax.set_title('误差的差别主要来自平均预测',loc='left',fontweight='bold',pad=12)
    ax.legend(loc='upper right',frameon=False,fontsize=10);ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True)
    fig.savefig(OUT/'quarter_example.png',dpi=170);fig.savefig(OUT/'quarter_example.pdf');plt.close(fig)
    fig,axes=plt.subplots(3,1,figsize=(10.8,8.4),sharex=True,layout='constrained');x=np.arange(len(q))
    for ax in axes:
        positions=np.flatnonzero(q.quarter.str.startswith('2017').to_numpy());ax.axvspan(positions.min()-.5,positions.max()+.5,color='#EAD9BF',alpha=.35)
        ax.grid(axis='y',alpha=.17);ax.set_axisbelow(True)
    axes[0].plot(x,q.volatility_bp,color=INK,marker='o',markersize=3);axes[0].set_ylabel('波动率（bp）');axes[0].set_title('完整季度数据：底色标出2017年',loc='left',fontweight='bold',pad=12)
    axes[1].plot(x,q.disagreement_mean_bp,color=BLUE,label='机构分歧',linewidth=2)
    axes[1].plot(x,q.mean_cell_rmse_bp,color=ORANGE,label='平均单元RMSE',linewidth=2)
    axes[1].set_ylabel('分歧与误差（bp）');axes[1].legend(frameon=False,loc='upper right')
    axes[2].bar(x,q.dispersion_variance_bp2/10000,color=BLUE,label='机构分歧部分')
    axes[2].bar(x,q.common_squared_error_bp2/10000,bottom=q.dispersion_variance_bp2/10000,color=ORANGE,label='平均预测偏离实际部分')
    axes[2].set_ylabel('平均平方误差（万 bp²）');axes[2].legend(frameon=False,loc='upper right')
    axes[2].set_xticks(x,q.quarter,rotation=65,ha='right',fontsize=9);axes[2].set_xlim(-.6,len(q)-.4)
    fig.savefig(OUT/'quarter_series.png',dpi=170);fig.savefig(OUT/'quarter_series.pdf');plt.close(fig)

def build():
    r,q_all,s,runtime,check=load();current_fe=json.loads((BASE.parent/'output/forecast_disagreement_metadata.json').read_text());q=q_all[q_all.forecast_basis.eq('current')].copy();n=r['sample'];d=r['decomposition']['current']
    def corr(sample,metric,basis='current',field='pearson_r'):
        rows=[x for x in r['correlations'] if x['sample']==sample and x['metric']==metric and x['forecast_basis']==basis]
        if len(rows)!=1:raise ValueError('Correlation semantic key is not unique')
        return rows[0][field]
    def omit(metric,year='2017'):
        rows=s[s.forecast_basis.eq('current') & s.scope.eq('omit_year') & s.omitted.eq(year) & s.metric.eq(metric)]
        if len(rows)!=1:raise ValueError('Sensitivity key is not unique')
        return float(rows.iloc[0].pearson_r)
    if not(d['mean_common_share']>.5 and r['year_2017']['mean_forecast_implied_change_bp']>0 and r['year_2017']['mean_realized_future_change_bp']<0):raise ValueError('Narrative predicates changed; revise interpretation')
    figures(q)
    primary=table(['相同预测、相同样本下的指标','与波动率的季度相关系数'],[
        ['Forecast Disagreement：机构预测的离散程度',f"{corr('common','disagreement_mean_bp'):.3f}"],
        ['预测误差：平均单元RMSE',f"{corr('common','mean_cell_rmse_bp'):.3f}"]])
    ex=q.set_index('quarter').loc[['2017Q2','2018Q3']]
    example=table(['季度','波动率','分歧','平均单元RMSE'],[[p,*[f'{v:.1f}' for v in row[['volatility_bp','disagreement_mean_bp','mean_cell_rmse_bp']]]] for p,row in ex.iterrows()])
    raw=table(['口径','分歧与波动率','预测误差与波动率'],[
        ['修改前原图，原有汇总方式',f"{corr('original_disagreement','forecast_disagreement_raw_bp','inherited'):.3f}",f"{corr('original_accuracy','rmse_fe_bp'):.3f}（原有固定效应调整）"],
        ['相同当前预测、相同单元、单元等权',f"{corr('common','disagreement_mean_bp'):.3f}",f"{corr('common','mean_cell_rmse_bp'):.3f}"],
        ['相同沿用预测、相同单元、单元等权',f"{corr('common','disagreement_mean_bp','inherited'):.3f}",f"{corr('common','mean_cell_rmse_bp','inherited'):.3f}"],
        ['当前预测，误差按机构行数加权',f"{corr('common','disagreement_mean_bp'):.3f}（仍为单元等权分歧）",f"{corr('common','pooled_row_rmse_bp'):.3f}"],
        ['共同样本，复用原有准确性调整',f"{corr('common','disagreement_mean_bp'):.3f}（分歧未加固定效应）",f"{corr('common','rmse_fe_bp'):.3f}"]])
    slopes=d['slopes_bp2_per_10bp_volatility']
    decomposition=table(['平方误差的组成','占总平方误差','与波动率的相关系数','波动率每高10 bp，对应的描述性变化（bp²）'],[
        ['机构分歧部分',f"{d['mean_dispersion_share']:.1%}",f"{corr('common','dispersion_variance_bp2'):.3f}",f"{slopes['dispersion_variance_bp2']:+,.0f}"],
        ['平均预测偏离实际部分',f"{d['mean_common_share']:.1%}",f"{corr('common','common_squared_error_bp2'):.3f}",f"{slopes['common_squared_error_bp2']:+,.0f}"],
        ['总平方误差','100%',f"{corr('common','mse_bp2'):.3f}",f"{slopes['mse_bp2']:+,.0f}"]])
    h=s[s.forecast_basis.eq('current') & s.scope.eq('within_horizon')].pivot(index='omitted',columns='metric',values='pearson_r');h.index=h.index.astype(int);h=h.sort_index()
    hcounts=s[s.forecast_basis.eq('current') & s.scope.eq('within_horizon') & s.metric.eq('mean_cell_rmse_bp')].set_index('omitted').quarters
    horizons=table(['剩余定盘交易日区间','有效季度数','分歧与波动率','平均单元RMSE与波动率'],[
        [f'{(i-1)*21+1}–{i*21}',int(hcounts.loc[str(i)]),f'{row.disagreement_mean_bp:.3f}',f'{row.mean_cell_rmse_bp:.3f}'] for i,row in h.iterrows()])
    years=table(['暂不包含的年份','分歧与波动率','平均单元RMSE与波动率'],[[year,f"{omit('disagreement_mean_bp',year):.3f}",f"{omit('mean_cell_rmse_bp',year):.3f}"] for year in sorted(q.quarter.str[:4].unique())])
    quarters=table(['季度','波动率（bp）','分歧（bp）','平均单元RMSE（bp）','平均预测误差占平方误差'],[
        [row.quarter,f'{row.volatility_bp:.1f}',f'{row.disagreement_mean_bp:.1f}',f'{row.mean_cell_rmse_bp:.1f}',f'{row.common_error_share:.1%}'] for row in q.itertuples()])
    c2=ex.loc['2017Q2'];sample=f"{n['rows']:,}条机构预测记录、{n['cells']:,}个日期×目标日期单元、{n['quarters']}个季度"
    report=f'''# 为什么分歧随波动变化，准确性却变化不明显？

**口径说明：这份报告解释固定效应实施前的原始分歧。当前主图已采用季度＋期限固定效应，其季度相关系数为{current_fe['dispersion']['quarter_correlation_with_volatility']:.3f}。下面的原始分歧会计分解不能直接套用到调整后的曲线。**

**数据支持的解释是：机构彼此的分歧，只是预测误差的一部分。平均预测离实际值有多远，在这份样本里更关键。**

- 对齐样本后，分歧与波动率的相关系数为 **{corr('common','disagreement_mean_bp'):.3f}**；预测误差与波动率为 **{corr('common','mean_cell_rmse_bp'):.3f}**。
- 平均预测偏离实际值的部分，占总平方误差约 **{d['mean_common_share']:.1%}**。
- **2017年是一个明显的“预测比较一致，平均方向却错了”的阶段。**
- 整体低相关对年份和期限敏感，还不能推广为所有预测期限的规律。

## 先确认比较的是同一批预测

Forecast Disagreement（预测分歧）衡量同一天、同一目标日期的机构预测相差多少。Forecast Accuracy（预测准确性）的现有指标是RMSE，即均方根误差；**数值越大，预测越不准**。

“单元”就是一个日期×目标日期的预测任务。这里先在每个单元内计算分歧和RMSE，再对季度内的单元等权平均。波动率沿用项目的观察日滞后20日市场收益率标准差，对季度内不同观察日期等权平均。

共同样本有{sample}，来自2016Q1–2021Q4的{n['institutions']}家机构。当前预测、沿用预测和实际目标中间价都可观察。只使用当前项目数据，没有补入目标覆盖以外的实际值。

{primary}

改用沿用预测，或者使用原有准确性固定效应调整，仍然得到“分歧相关性较高、误差相关性较低”。因此，**原图的样本、预测时点和汇总口径差别，不能解释主要现象。**

## 误差为什么没有跟着分歧一起上升

先想一个直观情况：所有机构都预测得很接近，但大家都偏离实际值。此时分歧很小，误差仍然可以很大。

在同一单元、同一批机构中，平均平方误差可以精确拆成：

**总平方误差 = 机构分歧部分 + 平均预测偏离实际值的部分。**

第二部分简称“平均预测误差”。它是机构平均预测的误差，不表示每一家机构的误差完全相同。

这里的平均预测误差部分占 **{d['mean_common_share']:.1%}**。按机构行数加权后仍为 **{d['row_weighted_common_share']:.1%}**。占比按季度等权、季度内单元等权计算，不是每一条机构记录同权。

更直接的解释来自两部分如何随波动率变化：分歧部分与波动率正相关；平均预测误差的平方与波动率为弱负相关，而且它的季度变化更大。两部分的方向抵消，使总误差与波动率的关系变弱。**占比大本身并不足以解释低相关；方向和变动幅度也必须一起看。**

## 数据里的具体例子

下面两季来自同一个共同样本口径。bp是基点，这里按汇率对数乘10,000计算。

{example}

2018Q3的波动率和分歧都更高，但平均单元RMSE更低。差别主要来自：2017Q2的机构平均预测离实际值更远。

![同一样本的两季对比。左图分别展示单元分歧和单元RMSE的季度均值；右图展示可相加的两部分平方误差。](quarter_example.png)

2017Q2，观察日中间价的单元均值约为 **{c2.average_current_fixing_level:.3f}**，机构平均预测约为 **{c2.average_forecast_level:.3f}**，目标日实际中间价约为 **{c2.average_target_fixing_level:.3f}**。USD/CNY表示一美元对应多少人民币；数值上升代表人民币贬值。预测指向贬值，实际却升值。

这些数值是季度内多个预测任务的均值，不是一条单独的预测路径。该季度 **{c2.fraction_cells_forecast_weaker_but_realization_stronger:.0%}** 的单元都出现“平均预测贬值、实际升值”。全年平均方向也如此，2017年的四季贡献了全样本季度平均预测误差平方总和的 **{r['year_2017']['fraction_quarter_mean_common_squared_error']:.1%}**。

## 结论的适用范围

暂不包含2017年的四季，预测误差与波动率的相关系数从 **{corr('common','mean_cell_rmse_bp'):.3f}** 升到 **{omit('mean_cell_rmse_bp'):.3f}**；分歧相关系数仍为 **{omit('disagreement_mean_bp'):.3f}**。这是年份敏感性检查，**不是建议删除2017年**。

期限也有差别。horizon（预测期限）是观察日至目标日剩余的定盘交易日数。例如22–42个定盘交易日的预测，误差与波动率的相关系数为 **{h.loc[2,'mean_cell_rmse_bp']:.3f}**，覆盖24个季度。较长期限的关系通常更弱。1–21日的相关系数更高，但只有13个有效季度，不能直接当作与全样本同范围的比较。

这次揭示了数据中的误差构成与相关性差异。它还没有识别出“为什么机构会一起错”的因果机制，例如是否由政策信息、共同信念或更新行为导致。本诊断计算原始分歧，不加入固定效应。后续用户已批准并实施主图的季度＋horizon FE（预测期限固定效应），完整实现见父模块docs/build_forecast_disagreement.md。

<details>
<summary>查看口径、分解与敏感性核对表</summary>

### 原图与共同样本的比较

{raw}

修改前原图的准确性包含机构、季度与期限的既有处理。诊断中的调整仅复用原实现，并写入独立目录；诊断中的分歧没有加入固定效应，修改前图表基准读取历史快照。该旧图分歧可用记录为{n['original_disagreement_usable_rows']:,}条，原图准确性为{n['original_accuracy_rows']:,}条。共同样本比原准确性少{n['common_excludes_original_accuracy_rows']:,}条记录。

### 两部分平方误差的方向

{decomposition}

最后一列是24个季度上平方误差对波动率的描述性直线斜率，不是因果效应，也没有报告显著性检验。两部分斜率之和等于总平方误差斜率。共同误差部分的季度标准差为{q.common_squared_error_bp2.std():,.0f} bp²，分歧部分为{q.dispersion_variance_bp2.std():,.0f} bp²。

主比较使用Pearson相关系数，即线性相关性。改用Spearman相关系数，即排名相关性，分歧为{corr('common','disagreement_mean_bp',field='spearman_r'):.3f}，平均单元RMSE为{corr('common','mean_cell_rmse_bp',field='spearman_r'):.3f}。因此不宜把“线性相关接近零”写成“完全没有关系”。

平均单元RMSE、先平均平方误差再开根号、把机构记录全部合并后计算RMSE，是三种不同汇总。后两种与波动率的相关系数分别为{corr('common','sqrt_mean_mse_bp'):.3f}和{corr('common','pooled_row_rmse_bp'):.3f}，主现象保持一致。

### 每次暂不包含一个年份

{years}

### 在同一预测期限区间内比较

期限区间沿用项目的每21个定盘交易日一组；不等于自然月。每一组都单独使用该组可观察季度和日期，没有加固定效应。

{horizons}

### 全部季度

{quarters}

![完整的24个季度。第三幅的柱高为平均平方误差，蓝色与橙色精确相加。](quarter_series.png)

</details>

<details>
<summary>查看分解公式、来源与实际验证</summary>

### 分解为什么成立

在一个单元内，把实际值记为y，第i家机构预测记为fᵢ。两者都先取对数，再乘10,000。平均预测记为f̄，机构数记为N。

1. 第i家的误差可以写成：y − fᵢ = (y − f̄) − (fᵢ − f̄)。这只是加上再减去同一个平均预测。
2. 两边平方，得到：(y − f̄)² + (fᵢ − f̄)² − 2(y − f̄)(fᵢ − f̄)。
3. 对机构求平均。由于f̄就是机构均值，平均的fᵢ − f̄等于0，交叉项消失。
4. 所以平均平方误差等于：(y − f̄)² + 机构预测的总体方差。

原分歧使用分母为N−1的样本标准差。将它平方，再乘(N−1)/N，才得到上面分母为N的总体方差。不能直接把原分歧的平方塞进公式。

两个组成部分在平方误差尺度可以相加。开根号后，两个组成部分的根号不能直接相加。这里没有做这类错误的RMSE分解。

### 来源与本次实际完成

- 输入是当前项目的机构/季度/期限分析面板与Consensus Alignment恢复沿用预测后的面板。目标实际值来自前者的目标日中间价。未读取旧项目数据或结果。
- 实际重算了共同样本的分歧、误差、两部分分解和敏感性。原有准确性加权固定效应实现只在诊断目录重跑。它不是分歧的新规格。
- 修改前的原分歧季度图与未经固定效应调整的RMSE已经独立复算，与已存数值一致。原运行的输入、代码和配置身份也一致。
- 所有{check['protected_asset_count']}个受保护原文件保持不变。完整逐行独立复核覆盖两种预测时点的{n['rows']:,}行、各{n['cells']:,}个单元。平方误差恒等式、行键与单元键、共同样本和相关系数核对已通过。
- 当前Python和包版本已记录；没有安装新环境，也没有把当前无依赖锁的运行称为锁定环境下完整重建。原始数据的上游构造本次未重新复制。

机器结果：[results.json](results.json)、[季度表](quarterly_diagnostics.csv)、[全部敏感性](sensitivities.csv)、[实际验证](independent_validation.json)、[运行与输入身份](runtime.json)。

变量定义：[单元数据字典](common_cells_codebook.csv)、[逐行数据字典](common_observations_codebook.csv)、[样本成员数据字典](sample_membership_codebook.csv)。完整规格在模块docs/specification.md。

</details>
'''
    (OUT/'diagnostic_report.md').write_text(report)
    front='---\npagetitle: "分歧、预测误差与波动率：数据诊断"\nlang: zh-CN\nengine: markdown\nformat:\n  html:\n    embed-resources: true\n    toc: false\n    theme: cosmo\n    css: report.css\n    title-block-banner: false\n---\n\n'
    (OUT/'report.qmd').write_text(front+report)
    (OUT/'report.css').write_text('body{font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;color:#253746;}main{max-width:920px;margin:auto;font-size:17px;line-height:1.8;}h1{font-size:1.85rem;}h2{font-size:1.3rem;margin-top:2rem;}h3{font-size:1.1rem;}details{margin:1.5rem 0;border:1px solid #d9e1e6;border-radius:8px;padding:1rem;}summary{font-weight:600;cursor:pointer;}table{font-size:.93rem;}img{max-width:100%;height:auto;}')
    rendered=subprocess.run(['/usr/local/bin/quarto','render','report.qmd','--to','html','--output','diagnostic_report.html'],cwd=OUT,capture_output=True,text=True)
    (OUT/'render.log').write_text(rendered.stdout+rendered.stderr)
    if rendered.returncode:raise RuntimeError(rendered.stdout+rendered.stderr)
    names=['diagnostic_report.md','report.qmd','report.css','diagnostic_report.html','quarter_example.png','quarter_example.pdf','quarter_series.png','quarter_series.pdf']
    meta={'generated_at_utc':datetime.now(timezone.utc).isoformat(),'analysis_runtime_sha256':digest(OUT/'runtime.json'),'canonical_results_sha256':runtime['output_sha256'],
          'independent_validation_sha256':digest(OUT/'independent_validation.json'),'generator_sha256':digest(Path(__file__)),'current_fe_metadata_sha256':digest(BASE.parent/'output/forecast_disagreement_metadata.json'),
          'environment':{'python':sys.version,'pandas':pd.__version__,'matplotlib':matplotlib.__version__,'platform':platform.platform(),'font_path':str(FONT.get_file())},
          'render':{'command':rendered.args,'returncode':rendered.returncode,'mode':'external Python injects validated canonical numbers into generated QMD; Quarto renders Markdown without a Jupyter kernel'},
          'visual_inspection':'pending','output_sha256':{name:digest(OUT/name) for name in names}}
    (OUT/'report_metadata.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
    print(json.dumps({'html':str(OUT/'diagnostic_report.html'),'render':'success','visual_inspection':'pending'},ensure_ascii=False))

if __name__=='__main__':build()
