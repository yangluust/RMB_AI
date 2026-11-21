"""Read adopted result authorities; generate the research narrative and slide plan."""
from pathlib import Path
import json,hashlib,subprocess,sys,platform
from datetime import datetime,timezone
import pandas as pd
ROOT=Path(__file__).resolve().parents[2]
CFG=ROOT/'report/config/current_meeting_brief.json';cfg=json.loads(CFG.read_text());OUT=ROOT/cfg['output'];OUT.mkdir(parents=True,exist_ok=True)
T='Consensus Coefficient c - Time Variation and Structural Breaks/'
C='Cleaned forecast showing real belief/'
paths={
'net':'Baseline Regression 20261015ver net Z/Revision Probability/output/results.json',
'intensity':'Baseline Regression normalized absolute Z/output/results.json',
'day':'Baseline Regression previous-day (non-cunulative)/output/results.json',
'matched':'Cumulative vs Previous-day — Common Sample/output/results.json',
'matched_effects':'Cumulative vs Previous-day — Common Sample/output/marginal_effect_comparison.csv',
'hprob':'01 Probability by Horizon/output/results.json','habs':'02 Absolute Revision Size by Horizon/output/results.json','hsigned':'03 Signed Revision by Horizon/output/results.json',
'pooled':C+'Consensus Coefficient c Estimation/output/consensus_coefficient/results.json',
'annual':C+'Annual Heterogeneity test on Consensus Coefficient c/output/annual_consensus_coefficient/results.json',
'annual_table':C+'Annual Heterogeneity test on Consensus Coefficient c/output/annual_consensus_coefficient/annual_c.csv',
'rolling':T+'Plotting 12-month Rolling c /output/results.json',
'correlations':T+'Plotting 12-month Rolling c /Volatility Comparison/output/indicator_comparison/correlations.csv',
'original_breaks':T+'Structural Break Tests for c/output/results.json',
'curve_breaks':T+'Structural Break Tests on Rolling c/output/results.json',
'trend':T+'Continuous Trend Segmentation of Rolling c/output/results.json',
'fixed_trend':T+'Continuous Trend Segmentation of Rolling c/output/fixed_count_summary.csv',
'conversion':T+'Cleaned forecasts by time-varing c/output/results.json',
'cleaned_regression':T+'Cleaned Forecast Regression using Rolling c/output/results.json',
'cleaned_effects':T+'Cleaned Forecast Regression using Rolling c/output/marginal_effect_comparison.csv',
'pairs':T+'Cleaned Forecast Regression using Rolling c/output/presentation_model_pairs.csv'
}
validations={
'net':'Baseline Regression 20261015ver net Z/Revision Probability/output/independent_validation.json',
'intensity':'Baseline Regression normalized absolute Z/output/independent_validation.json',
'day':'Baseline Regression previous-day (non-cunulative)/output/independent_validation.json',
'matched':'Cumulative vs Previous-day — Common Sample/output/independent_validation.json',
'hprob':'01 Probability by Horizon/output/independent_validation.json','habs':'02 Absolute Revision Size by Horizon/output/independent_validation.json','hsigned':'03 Signed Revision by Horizon/output/independent_validation.json',
'pooled':C+'Consensus Coefficient c Estimation/output/consensus_coefficient/independent_validation.json',
'annual':C+'Annual Heterogeneity test on Consensus Coefficient c/output/annual_consensus_coefficient/independent_validation.json',
'rolling':T+'Plotting 12-month Rolling c /output/independent_validation.json',
'correlations':T+'Plotting 12-month Rolling c /Volatility Comparison/output/indicator_comparison/validation.json',
'original_breaks':T+'Structural Break Tests for c/output/independent_validation.json',
'curve_breaks':T+'Structural Break Tests on Rolling c/output/independent_validation.json',
'trend':T+'Continuous Trend Segmentation of Rolling c/output/independent_validation.json',
'conversion':T+'Cleaned forecasts by time-varing c/output/independent_validation.json',
'cleaned_regression':T+'Cleaned Forecast Regression using Rolling c/output/independent_validation.json'
}
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def js(n):return json.loads((ROOT/paths[n]).read_text())
def frame(n):return pd.read_csv(ROOT/paths[n],float_precision='round_trip')
def num(x):return f'{int(x):,}'
def one(d,**keys):
 for k,v in keys.items():d=d.loc[d[k].eq(v)]
 assert len(d)==1,keys
 return d.iloc[0]
for n,p in validations.items():assert json.loads((ROOT/p).read_text())['status']=='passed',(n,p)
baseline=js('net');net=baseline['sample'];intensity=js('intensity')['common_parent'];day=js('day')['sample'];matched=js('matched')['sample'];pooled=js('pooled')['c'];annual=js('annual');at=frame('annual_table');rolling=js('rolling');br=js('original_breaks');cb=js('curve_breaks');tr=js('trend');conv=js('conversion');reg=js('cleaned_regression');cor=frame('correlations');effect=frame('matched_effects');ce=frame('cleaned_effects');pairs=frame('pairs')
maincorr=cor.loc[cor.timing.eq('same_window')&cor['sample'].eq('common_three_indicators')]
assert len(maincorr)==3 and maincorr.n.nunique()==1
assert net['rows']==js('hprob')['parent_rows']==js('habs')['parent_rows']==js('hsigned')['parent_rows']
assert reg['source_parent_rows']==net['rows'] and reg['matched_parent_rows']+reg['excluded_source_rows']==net['rows']
assert pairs.loc[pairs.view.eq('main'),'same_keys'].all() and len(pairs[pairs.view.eq('main')])==7
assert at.n_observations.sum()==annual['total_observations']==rolling['source_updates']==conv['source_updates']
assert reg['raw_update_rows']==reg['raw_up_rows']+reg['raw_down_rows']
labels={'fx_volatility_bp':'人民币汇率波动率','vix_percent':'VIX（美国股票市场的预期波动率指标）','disagreement_adjusted_bp':'调整期限构成后的预测分歧'}
ct='\n'.join(f'| {labels[x.indicator]} | {x.pearson:.3f} | {x.spearman:.3f} |' for x in maincorr.itertuples())
ant='\n'.join(f'| {int(x.year)} | {x.estimate:.3f} | [{x.wild_ci95_lower:.3f}, {x.wild_ci95_upper:.3f}] | {num(x.n_observations)} |' for x in at.itertuples())
sig=one(effect,reference='standardization_reference',model='signed_size',version='cumulative',fd_side='plus');sigday=one(effect,reference='standardization_reference',model='signed_size',version='previous_day',fd_side='plus')
pr=one(effect,reference='standardization_reference',model='probability_downward',version='cumulative',fd_side='plus');prday=one(effect,reference='standardization_reference',model='probability_downward',version='previous_day',fd_side='plus')
mu=one(effect,reference='standardization_reference',model='probability_upward',version='previous_day',fd_side='minus')
rawsig=one(ce,reference='standardization_reference',model_id='raw__signed_size',fd_side='plus');cleansig=one(ce,reference='standardization_reference',model_id='cleaned_original__signed_size',fd_side='plus')
models=sum(js(n)['estimated_models'] for n in ['hprob','habs','hsigned']);unavailable=sum(js(n)['unavailable_models'] for n in ['hprob','habs','hsigned'])
dates=', '.join(x['start_inclusive'] for x in br['segments'][1:])
summary=f'''---
title: "10月25日以来研究工作：当前采用版本与 meeting 主线"
format:
  html:
    embed-resources: true
    toc: true
    number-sections: false
lang: zh-CN
---

这次工作围绕三条主线：**反向响应是否依赖设定；机构与共识的关系是否随时间变化；清洗预测后反向响应是否保留。**
样本可比性已经明显改善。年度 c 差异有统计证据；自动搜索没有确认 c 的结构断点。
清洗后的主回归仍保留正 FD 与有符号修改量负相关的结果，但未识别其因果机制。
本总结仅采用截至{cfg['scope_end']}的当前有效结果，不列被覆盖版本。实际 PPT 尚未更新；后附逐页提纲。

## 一、汇报前先统一四个定义

- **FD（Fixing Deviation）**：中间价相对既有模型拟合值的日度偏离；正 FD 对应人民币贬值方向的信号，负 FD 对应升值方向。它具有既有事后信息限制，不直接等同于当时可见的外生政策冲击。
- **预测上调／下调**：汇率为每美元对应的人民币数。上调表示人民币贬值预测，下调表示人民币升值预测。
- **V**：原 baseline 标准化后的汇率波动率。V=0表示原标准化总体的平均参考水平，不是汇率没有波动。
- **c**：在预测水平回归中，机构最新预测对上一个 fixing 日同目标市场共识的条件系数。它与 FD 回归中的信号系数不是一个量，也不能自动解释成纯粹的从众权重。

此处未加限定的 baseline 始终指 Baseline Regression20261015ver net Z。基准模型里的概率、signed size（有符号修改幅度）和 absolute size（绝对修改幅度）回答不同问题；不能把概率上“更容易修改”解释成每次修改必然更大。

## 二、问题1：篮子数据缺失是否让累计基准丢掉过多观测？

**问题。** 累计区间只要某日 basket 日变动缺失就删整条观测，会损失大量可用预测记录。

**已采用处理。** 保留原累计窗口：上次预测修改之后，到本次观察日的上一 fixing 日。缺失日 basket 的累计贡献记0；原始缺失记录和缺失天数标记保留。FD和市场价格缺口仍按原严格规则处理。h≤252包含252。

这不等于用上次已知“日变动”重复填充，也不代表观察到真实零变动。它是一项明确的缺失处理假设。

**当前产物。** 净累计 baseline 有{num(net['rows'])}条概率观测、{num(net['outcome_counts']['D'])}次修改；平均每日绝对 FD 版本有{num(intensity['rows'])}条观测、{num(intensity['D'])}次修改。两版各7项模型和原有相关系数比较／对称性检验都随当前基准更新，并有独立验证。

**命名清理。** 净累计先求带符号的总和再分正负；平均每日绝对 FD 先逐日取绝对值，再累计并除以预期 fixing 天数。两者不是同一个信号。平均每日绝对版本在V=0参考处的七项FD主效应均未达到5%，不能由此断言所有波动率状态下都无关系，也不能把它当作严格同样本口径检验。

**这一层解决了什么。** 得到了可追溯、样本更充分的当前基准；尚未证明 basket 缺失日真实变动为0。

## 三、问题2：反向响应是否只是“累计很久”造成的？

**问题。** 累计信号和前一天信号可能反映不同信息。直接换模型后系数变化，还可能来自样本变化。

**单日版本的处理。** FD取上一 fixing 交易日的日度偏离值，FD本身不再差分。市场价格和basket取该日相对再前一 fixing 日的变动。三个指标统一到同一天；真实缺失剔除，不把更早日变动当作前一天，也不继承累计版篮子零贡献规则。保留原固定效应、波动率尺度和日期聚类。其独立样本为{num(day['rows'])}条、{num(day['outcome_counts']['D'])}次修改。

**再控制样本。** 两版取完全相同的{num(matched['common_rows'])}条观测、{num(matched['counts']['D'])}次修改，重跑两套各7项模型。

**当前可讲的发现，均在V=0参考处。**

- 正FD与下调概率：累计版为{pr.reported_effect:.3f}个百分点／100 log bp FD，p={pr.p_value:.4f}；单日版为{prday.reported_effect:.3f}，p={prday.p_value:.3f}。单日证据更不精确，不能说两系数差异已经显著。
- 负FD幅度与上调概率：单日版为{mu.reported_effect:.3f}个百分点，p={mu.p_value:.3f}，仍有反向关系的证据。
- 正FD与有符号修改量：累计版{sig.reported_effect:.2f}、p={sig.p_value:.4f}；单日版{sigday.reported_effect:.2f}、p={sigday.p_value:.3f}，均为负。

因此，**结果没有整齐地翻转；概率和幅度反应对窗口的敏感性不同。** 不能把一个模型显著、另一个不显著当成正式差异检验。单日和累计信号的现实变动尺度不同，也不能只因同为100 bp单位就把系数绝对值大直接解释成经济效应更强。

**尚未拆开的部分。** 共同样本同时切换了FD、市场和basket的窗口。已排除观测组成差异，但还不能把剩余差异单独归于FD窗口。下一步可在同样本上逐项替换窗口；这项新回归尚未执行。

## 四、问题3：反向响应是否集中在特定预测期限？

**处理。** 沿用H=ceil(h/21)的12组，即每组21个fixing交易日，不是自然月。每组单独估计，仅去掉期限固定效应，其他设定与当前净累计baseline相同。完成{models}个模型；{unavailable}个幅度模型明确记为样本不足。图从左到右H=12→1，并叠加全样本baseline点估计与95%区间。

**发现。** 在V=0，正FD与有符号修改量在多个组仍为负，例如H=2、3、4、6、12逐点达到5%。它不是只在某一个期限才出现；也没有据此建立一条平滑、单调的期限规律。绝对幅度和方向模型存在较宽区间与组间异质性。

**边界。** H=1只有1,165条概率观测、20个日期、31次修改；实际剩余日只覆盖19–21日，并不完整覆盖1–21日。四项幅度模型样本不足。机构声誉成本是可能解释，尚未检验；修改数量少不等于修改率一定低。未做正式跨期限相等检验或跨期限多重检验校正。

## 五、问题4：如何估计机构与市场共识的关系，同时控制不确定性？

**当前 c 方程。** 因变量为更新后的预测水平；解释变量为先前同目标原始市场共识（其系数为c）、先前市场价格、人民币／美国2年期利差、美元指数单步变动、VIX和人民币汇率波动率。固定效应为机构、观察年和期限组；工作聚类为观察年×期限组。它与FD基准的观察季度FE／日期聚类不同。

**波动率口径。** 过去20个fixing交易日的汇率对数收益率标准差，滞后1个fixing交易日，非年化。保留VIX。使用已有2015年实际历史价格补足初始窗口，没有插值或用0补价格，并保留原{num(annual['total_observations'])}次修改。

**Pooled c（全样本共同系数）。** 当前c={pooled['estimate']:.4f}，95%区间[{pooled['ci95_lower']:.4f}, {pooled['ci95_upper']:.4f}]。这是条件关联，不是已经识别的私人信息或结构性从众参数。

**分年 c。** 每年分别估计，其他系数和可识别固定效应也允许按年变化。年度相等的wild-bootstrap联合检验p={annual['joint_equality_test']['wild_cluster_bootstrap_p']:.4f}，拒绝六年全部相等；不代表每两年都不同。

| 年份 | c | 95% wild-bootstrap区间 | 修改数 |
| --- | ---: | --- | ---: |
{ant}

**已厘清的估计含义。** Pooled c不应被当作分年或分段c的按样本量简单平均：其他系数／固定效应是否共同约束，会改变c的条件估计。2021负c保留，不截断；负系数本身不证明机构主动反共识。机构组成和公共信息代理的拟合也会影响它。

## 六、问题5：如何避免用年末边界强行划分 c 的变化？

**处理。** 当前统一用报告日前6个自然月＋后6个自然月的完整窗口，包含报告当日；精确区间为[t−6月,t+6月)。首尾不足不估计，不缩短、不补共同c。每个fixing锚点重估整个预测水平方程，保存c、逐点95%区间和窗口有效修改数。

**当前结果。** {num(rolling['estimated_windows'])}个有效窗口，{rolling['first_estimated_anchor']}–{rolling['last_estimated_anchor']}；每窗{num(rolling['window_updates_min'])}–{num(rolling['window_updates_max'])}次修改，中位数{num(rolling['window_updates_median'])}。c点估计范围[{rolling['c_min']:.3f}, {rolling['c_max']:.3f}]。

**解决的部分。** 能同时看走势和估计精度，不再把每年最后一天当作经济断点。

**边界。** 这些是使用未来信息的事后估计；相邻窗口高度重叠，{num(rolling['estimated_windows'])}点不是相互独立的{num(rolling['estimated_windows'])}次证据。逐点区间不是整条曲线的同时置信带。

## 七、问题6：c 的起伏能否和可解释的市场状态联系起来？

**处理。** 与人民币波动率、VIX、调整期限构成后的预测分歧分别画对照图。主比较用同一前后半年窗口内的指标等日权平均值；三者共同有效样本为{num(maincorr.n.iloc[0])}个日期。另保留同日指标对照。分歧先在同日同目标的机构预测中计算，再沿用已有期限效应调整；没有把时间变化扣掉。

Pearson衡量数值的线性共同变化；Spearman衡量高低排序是否一致。

| 指标 | Pearson | Spearman |
| --- | ---: | ---: |
{ct}

**当前结论。** 这三项中，调整期限构成后的预测分歧具有最大的绝对相关系数，方向为负。人民币波动率没有显示教授假设例子中的很强反向关系。VIX的线性正相关与很弱的排序相关并存，不宜称为稳定的单调关系。

**边界。** 这是描述性共变，没有独立日p值。窗口平滑、共同使用预测数据、机构／目标构成仍可能影响结果。“三项中最大”不等于已正式检验它显著强于其余两项，也不构成机制识别。最终PPT保留这一3×2数值表。

## 八、问题7：曲线看起来在变，能否确认结构断点？

三种工具必须分开讲。

| 工具 | 真正在问什么 | 当前采用的结果 |
| --- | --- | --- |
| 原预测水平方程断点搜索 | 分段后，整套回归关系是否改善；c是否也不同 | 整体p={br['selection']['global']['p_value']:.4f}；c相等p={br['c_equality']['p_value']:.4f}；选中{br['selected_breaks']}点，触及允许上限 |
| 直接对滚动c曲线做均值断点检验 | 在保留原始估计噪声、窗口重叠和其他系数变化后，曲线变化是否超出模拟解释 | 主检验p={cb['models']['6']['bootstrap_p_value']:.4f}，选中{cb['models']['6']['selected_breaks']}点；12个月补充p={cb['models']['12']['bootstrap_p_value']:.4f} |
| 连续趋势分段 | 用首尾相接的直线概括走势 | 原2%描述性惩罚选择{tr['selected_knots']}个候选斜率转折；另展示2／3／4／5点，不做显著性检验 |

原方程当前候选边界：{dates}。它们是整体回归的分界，不自动是c的断点。每段至少12个自然月，其他系数与可识别FE按段重新估计。整体显著与c未显著可以同时成立。

直接曲线检验的主最短段为6个自然月，12个月作补充；每次模拟从原始预测层重构整条滚动曲线并重新搜索日期与数量。它处理了由重叠窗口带来的依赖，**但没有单独估计“自相关系数在哪一天发生断点”**。

连续趋势按每段至少6自然月、等锚点权重、各段连续拟合。多个转折的搜索使用固定种子与多起点，不能声称已经证明全局最优。拟合线的转折不是峰谷必然反转，也不是显著事件日期。

**如何处理看似矛盾的结果。** 年度相等检验、自动断点搜索和曲线检验使用不同的分段约束、原假设和搜索校正。年度拒绝相等，不意味着搜索校正后必然确认某几个日度断点；非拒绝也不证明c恒定。不能用居中平滑曲线的视觉不匹配否定原方程检验。

## 九、问题8：用随时间变化的 c 清洗后，原来的反向关系还在吗？

**清洗方法。** 对一份报告的原预测f、上一个fixing日原始共识F和该报告自己的原始滚动c，构造b=(f−cF)/(1−c)。不使用刚才的分段拟合线。不按c符号／显著性筛选，不截断。前后报告各用自己的c与共识，再计算10000×[log(b当前)−log(b前次)]。未更新的报告冻结，不因c移动制造修改。

**可用性。** 预测构建层有{num(conv['converted_report_states'])}份报告、{num(conv['cleaned_daily_observations'])}条持有观测和{num(conv['paired_cleaned_updates'])}次双端修改；与当前baseline相交后，回归层为{num(reg['matched_parent_rows'])}条观测、{num(reg['raw_update_rows'])}次修改。两层是不同的样本，不应混报。回归内{num(reg['direction_reversals'])}次方向反转全部保留。

**配对比较。** Main主表固定原始方向；Raw是在相同观测上重新估计的当前net baseline，Cleaned使用清洗后的幅度及前期预测控制量。Supplement补充表按清洗方向重分组，方向幅度样本可不同。七组主比较共14个拟合，另4个改变方向定义的补充拟合，均独立核验。

**当前发现。** 在V=0，正FD与有符号修改量的负相关在清洗后仍保留：配对Raw为{rawsig.reported_effect:.2f}（p={rawsig.p_value:.4f}），Cleaned为{cleansig.reported_effect:.2f}（p={cleansig.p_value:.4f}），单位为log修改bp／100 log bp FD。因此不能简单把原反向关系全部归为已被这一共识调整消除的现象。其他概率／绝对幅度模型逐项看，不能概括成“所有结果都稳健”。

**边界。** 主表概率的实际修改事件／方向不变，所以其差异来自前期预测控制项，不是清洗改变了机构真实报告频率。标准误仍把估计出的c当固定值；未传播c误差及重叠窗口的第一阶段不确定性，也没有正式Raw−Cleaned系数差异检验。清洗值不是观察到的私人信念。

## 十、哪些已经回答，哪些仍待回答

**已有清楚证据／完成的诊断。**

1. 两个累计基准、单日版、共同样本比较和期限分组均已估计并独立核验。
2. 在共同样本上，反向响应未因改成单日信号而整齐翻转；概率与幅度的表现不同。
3. 当前含VIX及汇率波动率的年度c拒绝六年完全相等。
4. 自动搜索尚未确认c自身的结构断点；连续折线只提供描述。
5. 预测分歧与c负相关；它在三项对照指标中绝对相关最大，仍不是因果证据。
6. 采用原始滚动c清洗并配对后，正FD与signed revision的负相关仍保留。

**尚未回答／没有实现。**

- 在相同观测上逐项切换FD和market／basket窗口，分开解释单日与累计差异。
- 正式跨期限系数差异及适当的多重检验；已有逐点图不能替代它。
- 专门针对自相关结构变化的估计／断点检验；已完成的整条曲线模拟不等同于它。
- 清洗回归的完整两阶段推断，及Raw／Cleaned系数差异的正式检验。
- 反向关系的因果机制、负c的行为解释，以及机构组成变化的影响。
- 最新全套结果的meeting PPT尚待制作。旧年度c清洗回归不作为本次更新后的证据。

建议下一步优先与教授确认：**是否在共同样本内逐项替换信号／控制窗口，定位反向响应究竟依赖哪一个信息窗口。** 其他检验是可以讨论的后续，不把它们都当作本次汇报前必须完成的任务。

## 十一、可复现性与成果整理

本轮不仅更新点估计，还保存了原始输入身份、样本键、日期／单位定义、实际参数、依赖版本、独立估计核验、模拟权重和结果驱动图表。多个模块有局部Git；项目根目录的环境与版本管理仍未完全统一。此总结只读取已保存当前结果，没有重跑模型、修改源数据、改PPT或发送资料。

会议录音要求已做逐项映射；本轮补做了单日、期限、c与市场状态、断点及清洗比较。阅读／邮件送达／约会情况不能只凭本地文件认定完成或未完成。PPT中应报告已执行的研究，不把讨论建议写成已识别机制。

[查看逐页PPT提纲](PPT_OUTLINE_CN.html)
'''
(OUT/'RESEARCH_SUMMARY_CN.md').write_text(summary)
# Page plans: title / task in the reasoning chain / figure or evidence / purpose in meeting.
pages=[
(1,'这次要回答的三个问题','给出反向响应、期限、共识调整三条问题线','一张问题地图，标出已完成与未解决','重点'),
(2,'统一方向和单位','解释FD正负、汇率上调下调、V=0及c含义','符号对照表；只定义meeting中会反复用的量','重点'),
(3,'两条样本链，不是一条漏斗','区分FD基准样本与c估计样本，再解释清洗后的交集','分支样本图；基准232178、c5879、配对218271各有不同含义','按需'),
(4,'为什么调整basket缺失处理','说明原问题与当前零贡献假设；保留原始缺失标记','累计区间示意及缺失审计，不展示被覆盖的旧系数','按需'),
(5,'当前基准的两种FD口径','净累计与平均每日绝对值各回答什么；强调计算顺序','公式／示意；net不除天数，强度先绝对值再除天数','按需'),
(6,'当前net baseline的概率与signed发现','把“是否更新”和“往哪改”分开；建立后续需要解释的现象','当前概率及signed FD效应图；注明V=0和CI','重点'),
(7,'绝对幅度与强度口径的补充发现','避免把频率、方向、幅度混讲；不把非显著说成无效应','三类绝对幅度小图；平均每日绝对FD作为另一口径','按需'),
(8,'为什么做上一交易日版本','提出累计长短可能影响反应；先说明比较目标','累计窗口与t−1窗口并排示意','按需'),
(9,'单日版究竟怎么构建','FD不再差分，price/basket是一日变动，统一t−1，缺失剔除','三行时间轴，避免所有变量都被称作“差分”','重点'),
(10,'先让两个模型用相同观测','把样本差异从窗口比较中移除','共同样本228454及4358次修改；两版本都重估','重点'),
(11,'共同样本：概率反应怎样变化','正FD下调证据不精确；负FD上调关系仍可见；不是整齐翻转','三概率配对点估计／95%CI；不把显著性差别当差异检验','重点'),
(12,'共同样本：signed与absolute怎样变化','signed正FD仍为负；绝对幅度证据更弱／区间更宽','signed主图＋absolute补图；提示真实变动尺度不同','按需'),
(13,'为什么再按期限拆开','近到期与远到期可不同，原H固定效应不足以展示斜率异质性','H=ceil(h/21)；只去掉horizon FE，其余相同','按需'),
(14,'期限与修改概率','观察概率反应在哪些组较清楚，不追逐单个星号','H=12→1，叠加pooled baseline与CI','重点'),
(15,'期限与signed revision','反向关系并非只出现于一个期限；不声称单调关系','12组signed效应与区间，H1缺失清晰标注','按需'),
(16,'期限与absolute revision','区分总体幅度与方向条件幅度，突出估计精度','三类绝对幅度图或分面，保留宽区间','按需'),
(17,'期限分析能回答到哪里','H1实际只含19–21日；样本不足不代表零效应或已验证声誉机制','支持度／修改数小表；列明未做组间相等检验','按需'),
(18,'c方程与FD方程是两个问题','c来自预测水平回归，说明先前共识与公共信息控制','一条level方程＋与revision方程的对照','按需'),
(19,'c为何同时控制VIX和人民币波动率','说明两种不确定性指标，以及历史价格如何支持初始窗口','当前控制清单＋20 fixing日、lag1、非年化示意','按需'),
(20,'当前pooled c与置信区间','给出全样本条件共识系数；避免当作纯粹从众权重','0.4221及CI；5879次修改，数据自动读取','重点'),
(21,'分年c：差异是否有证据','年度点与wild区间、联合相等检验一起看','六年森林图；联合p0.0001，负c不截断','重点'),
(22,'为什么pooled不是分段c的简单平均','其他系数／FE是否共同约束会改变c；避免误读年度与断点检验','当前pooled与年度受限共同c的规格对照；不展示已被覆盖模型','按需'),
(23,'居中滚动c的窗口怎么定义','前后各6自然月、含当日、仅完整窗口；明确未来信息','时间轴；首尾不估计，无c补值','按需'),
(24,'滚动c：走势、95%区间与样本数','看变化，也看精度；1216个点不是独立样本','当前c＋逐点CI＋窗口N的上下两图','重点'),
(25,'c与人民币波动率','同窗口、同日期比较；检验教授举例是否在数据中出现','新c与同窗口平均FX波动率图；对齐与N说明','按需'),
(26,'c与VIX','解释线性正相关但排序相关很弱','同尺度标准化形状图；不抹去2020等特殊时期','按需'),
(27,'c与调整期限后的预测分歧','分歧是同日同目标机构分散程度，先调期限构成','当前对照图；保留时间变化和定义说明','按需'),
(28,'三指标相关性3×2总结','Pearson与Spearman并排；指出三项中绝对相关最大的是分歧','严格3行×2个数值列，样本1196及负方向不省略','重点'),
(29,'三种“分段”各自回答什么','原方程断点、曲线均值断点、连续趋势分段分开','三栏：对象／原假设或目标／能说什么','按需'),
(30,'原回归如何搜索日期与数量','整套方程先共同估，再搜索分段，允许其他系数和FE变化','四步示意＋12自然月最短段＋模拟排除偶然改善','按需'),
(31,'原回归：整体变化不等于c变化','整体p0.0005，c相等p0.945；四点触及上限','分段c＋条件区间＋样本数；标出四个当前日期','重点'),
(32,'直接检验c曲线：为何未确认断点','重估整条曲线的模拟保留重叠与nuisance变化；主p0.5385','观察曲线、候选均值线及null分布；正式选中0点','重点'),
(33,'连续趋势：2／3／4／5点都长什么样','提供走势摘要，和显著性检验区分；供教授选择表述密度','相同坐标与图框2×2总览；自动2%选择5点不是显著性','按需'),
(34,'如何用原始滚动c清洗一份预测','b=(f−cF)/(1−c)，F仍为原始共识；不用分段近似线','公式＋一份报告信息来源，保留负c和边界规则','重点'),
(35,'如何计算修改量且不制造新修改','前后报告各用自己c；旧报告冻结；两端均需可转换','两个报告端点图；构建层4770与回归层4069分开','重点'),
(36,'清洗后的共同样本与baseline配对','Raw也在相同观测上重估；方向反转不删除','218271共同观测、4069次修改、260次回归内方向反转','重点'),
(37,'主表结果：反向关系是否保留','固定原始方向；signed正FD负相关仍保留；概率事件本身不变','七模型效应图，重点讲signed与上调幅度；CI必须保留','重点'),
(38,'补充表：改按cleaned方向分组会怎样','方向概率同一分母；方向幅度样本可能变化','主表／补充表含义对照及方向数；可追问时展示','按需'),
(39,'现在能说什么、还不能说什么','把有统计证据、描述性发现、机制未识别分层','四至六条证据强度总结，避免“全不显著”或“全稳健”','重点'),
(40,'请教授决定下一步的优先问题','优先拆分FD与市场／basket窗口；明确c用途和后续推断要求','两三项明确讨论题，不把未做工作写成既定结论','讨论'),
(41,'备查：篮子缺失、FD构造与信息日期','给出缺失标记、零贡献假设及事后信息范围','既有样本审计／来源说明，不引入新敏感性结果','备查'),
(42,'备查：两种FD口径和标准化','解释net、日绝对平均、V尺度与单位不可混比','定义表＋当前normalized absolute七模型表','备查'),
(43,'备查：共同样本14项结果','需要追问时查各概率／幅度的完整系数与区间','模型目录及当前14项对照表链接／关键表','备查'),
(44,'备查：期限样本与全组结果','含H1真实支持、组内样本和跨组推断限制','支持度表＋完整结果入口','备查'),
(45,'备查：c全部控制变量和年度区间','解释first-stage controls、wild confidence sets、34家共同机构','当前pooled／annual完整系数和支持诊断','备查'),
(46,'备查：断点模拟和自相关边界','重叠依赖已进入模拟；专门AR系数断点检验未做','校准设计、保守性、条件nuisance分段及未实现事项','备查'),
(47,'备查：固定2个转折点','展示最粗略摘要','最新单独2点图，三个连续阶段','备查'),
(48,'备查：固定3个转折点','展示增加一处斜率变化的取舍','最新单独3点图','备查'),
(49,'备查：固定4个转折点','展示中等细节摘要','最新单独4点图','备查'),
(50,'备查：固定5个转折点','展示当前主惩罚选择对应的细节','最新单独5点图；不是显著断点','备查'),
(51,'备查：清洗报告与可用性','说明首尾不可转换、2016部分有效、旧报告可持有到较晚日期','报告／日持有／双端修改／baseline交集四种样本数','备查'),
(52,'备查：七组主表与方向补充完整结果','保留所有系数和推断说明的可追溯入口','两套当前报告目录、模型配对及c固定条件推断说明','备查')]
assert len(pages)==cfg['proposed_main_slides']+cfg['proposed_backup_slides'];assert [p[0] for p in pages]==list(range(1,len(pages)+1))
pd.DataFrame(pages,columns=['page','title','reasoning_task','display','meeting_role']).to_csv(OUT/'slide_plan.csv',index=False)
outline='''---
title: "Meeting PPT提纲：问题—处理—证据—边界"
format:
  html:
    embed-resources: true
    toc: true
lang: zh-CN
---

建议40页主材料＋12页备查，共52页。它是一份可跳转的meeting资料册，不要求逐页讲完。优先讲约18–20页；教授追问时再跳到相应细节。每个模块保留同一种结构：问题、具体设定、结果图、结论边界。

本次只生成提纲，未创建或改动PPT。未来继续沿用既有红／灰视觉风格和英文图表，配中文讲稿。新的最终汇总必须从本次选择的当前结果重新生成；旧PPT的系数不直接复用。

## 制作原则

- 一页承担一个解释任务；设置页优先用时间轴、两份报告端点图和样本分支图。
- 结果以点估计＋95%区间、样本支持和明确单位为主，不只列显著星号。
- 变量正负与预测上调／下调含义固定；所有概率与幅度图清楚标注单位。
- 所有具体数字从当前保存结果读取；same-window相关性表只用三指标共同样本。
- 原方程断点、c曲线断点和描述性折线分开，不用同一个标题混称结构断点。
- 主表固定原始方向；补充表清洗后方向重新划分；不把组间组成变化当成纯粹清洗效应。
- 每页注明证据类型：条件回归／描述性共变／正式检验／描述性趋势拟合。所有p值保留对应原假设。
- 尚未完成的跨期限比较、专门自相关结构检验和两阶段推断只列在边界或讨论页。

## 逐页安排

'''
for p,title,task,display,role in pages:
 outline+=f'### 第{p}页｜{title}【{role}】\n\n**这一页回答：**{task}。\n\n**怎么展示：**{display}。\n\n'
outline+='''## 模块之间怎样衔接

1. 从当前基准的反向关系出发，说明它为什么值得进一步核对。
2. 先改信号窗口，再固定共同观测，避免把样本差异误当成行为差异。
3. 按预测期限展开，回答全样本是否掩盖异质性，不追逐某一个显著组。
4. 转向共识系数c，展示其估计设定、年度差异、滚动走势与精度。
5. 将市场状态对照、正式断点检验和描述性趋势整理成三种不同证据。
6. 最后用原始滚动c清洗预测，在相同样本上重新估计baseline作比较，回到最初的反向关系问题。

结尾应把“已经完成的识别排查”和“仍待识别的机制”清楚分开。建议教授优先决定是否做共同样本的逐项窗口替换；不承诺尚未实施的检验结果。

[返回完整研究总结](RESEARCH_SUMMARY_CN.html)
'''
(OUT/'PPT_OUTLINE_CN.md').write_text(outline)
# Named result evidence exported for future slides; no model estimation.
maincorr.to_csv(OUT/'correlation_table_source.csv',index=False)
at[['year','estimate','wild_ci95_lower','wild_ci95_upper','n_observations']].to_csv(OUT/'annual_c_source.csv',index=False)
claims={'net_rows':net['rows'],'net_updates':net['outcome_counts']['D'],'previous_day_rows':day['rows'],'previous_day_updates':day['outcome_counts']['D'],
'matched_rows':matched['common_rows'],'matched_updates':matched['counts']['D'],'horizon_estimated_models':models,'horizon_unavailable_models':unavailable,
'pooled_c':pooled,'annual_joint_p':annual['joint_equality_test']['wild_cluster_bootstrap_p'],'rolling_windows':rolling['estimated_windows'],
'original_break_global_p':br['selection']['global']['p_value'],'original_break_c_p':br['c_equality']['p_value'],
'curve_break_primary_p':cb['models']['6']['bootstrap_p_value'],'curve_break_sensitivity_p':cb['models']['12']['bootstrap_p_value'],
'cleaned_regression_rows':reg['matched_parent_rows'],'cleaned_regression_updates':reg['raw_update_rows'],'cleaned_regression_reversals':reg['direction_reversals'],
'signed_fd_raw_paired':{'effect':rawsig.reported_effect,'p':rawsig.p_value},'signed_fd_cleaned_paired':{'effect':cleansig.reported_effect,'p':cleansig.p_value},
'correlation_table':maincorr.to_dict('records'),'slides':len(pages)}
(OUT/'selected_current_results.json').write_text(json.dumps(claims,ensure_ascii=False,indent=2)+'\n')
for title,mapping in [('Numeric result authorities',paths),('Independent validation authorities',validations)]:
 if title=='Numeric result authorities':source_text='# Current source registry\n\nCurrent adopted numbers only; no archive/before or superseded result files selected. Scope: work since2026-10-25, current state through2026-10-27.\n\n'
 source_text+='## '+title+'\n\n'+'\n'.join(f'- {key}: {path}' for key,path in mapping.items())+'\n\n'
(OUT/'SOURCE_REGISTRY.md').write_text(source_text)
manifest={str(p):sha(ROOT/p) for p in sorted(set(paths.values())|set(validations.values()))}
meta={'generated_at_utc':datetime.now(timezone.utc).isoformat(),'effective_config':cfg,'actual_command':sys.argv,'python':platform.python_version(),'pandas':pd.__version__,'input_sha256':manifest,
'generator_sha256':sha(Path(__file__)),'config_sha256':sha(CFG),'validation':{'selected_validation_records_passed':len(validations),'sample_arithmetic_and_source_keys':'passed','common_three_indicator_sample':'passed','seven_main_pairs_matched':'passed','annual_source_count':'passed','slide_count_and_order':'passed'},
'estimation_performed':False,'source_data_modified':False,'ppt_modified':False,'root_git_available':(ROOT/'.git').exists()}
(OUT/'run_metadata.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'status':'generated','main_slides':40,'backup_slides':12,'current_authorities':len(paths),'validation_records':len(validations)},ensure_ascii=False))
