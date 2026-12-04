"""Update result-dependent handoffs from the verified FE and raw-diagnostic records."""
import json
from pathlib import Path
from build_forecast_disagreement import BASE,ROOT,OUTPUT,sha256_file

def main():
    m=json.loads((OUTPUT/'forecast_disagreement_metadata.json').read_text());v=json.loads((OUTPUT/'forecast_disagreement_validation.json').read_text())
    if v['status']!='passed':raise ValueError('FE validation not passed')
    d=BASE/'Accuracy Volatility Diagnostics';r=json.loads((d/'output/results.json').read_text());dv=json.loads((d/'output/validation.json').read_text())
    sample=m['sample'];corr=m['dispersion']['quarter_correlation_with_volatility'];old=m['dispersion']['raw_quarter_correlation_with_volatility']
    (ROOT/'docs/forecast_disagreement_fe_handoff.md').write_text(f'''# Forecast Disagreement：季度与期限固定效应交接

更新日期：2026-10-08。用户明确批准覆盖此前无FE主版本，并同步by time与by state图及相关说明。FE是固定效应；time由当前观察日所属季度确定，horizon沿用每21定盘交易日一组。

## 已实现与当前入口

当前模块：Replica of Issac‘s 2.5——Prediction influenced by volatility/Forecast Disagreement/。

- by time：原始单元分歧对季度与期限分类效应回归；在共同期限构成下展示各季度水平。
- by state：原始单元分歧对季度和期限×波动状态联合类别回归；在共同季度构成下展示每个期限/状态水平。联合类别保留交互项，不强制三条曲线平行。
- 每个date × target单元权重为1。分歧始终先计算沿用机构预测对数的样本标准差乘10,000，再调整。没有机构FE、目标FE、第二次开根号、截断或取绝对值。
- 原输出路径的CSV、两组PNG/PDF与metadata已覆盖。forecast_disagreement_fe_bp是当前曲线；raw字段保留为审计，不是主图。

完整定义与支持假设见模块docs/build_forecast_disagreement.md。共享实现code/fe_standardization.py用于两类图；主入口build_forecast_disagreement.py，独立验证validate_forecast_disagreement.py。

## 本次实际结果与验证

- {sample['rows_used_with_volatility']:,}条机构预测行、{sample['date_target_cells']:,}个日期×目标单元、{sample['dates']:,}个观察日。季度与状态图使用同一批单元；样本与原始SD逐一一致。
- 季度曲线{m['quarterly']['quarters']}点；期限×状态曲线{m['horizon_state']['nodes']}点。两个模型设计矩阵均满秩，没有负调整节点。
- 调整后季度分歧与波动率相关系数为{corr:.9f}，原始口径为{old:.9f}。这是描述性相关性，不是因果效应或显著性检验。
- 三项解析小样本测试实际通过：非平衡期限构成调整且季度差异保留、状态曲线可非平行、秩不足明确报错。
- 独立scipy QR、完整反事实均值、聚合后单元数加权回归均与两类曲线一致。原始SD、季度原始均值、波动率及状态阈值一致。
- {v['protected_other_assets_unchanged']}个其他受保护文件保持不变，包括全部输入、其他四项事实及FD/Baseline/Two-Part数值结果。另有{len(v.get('authorized_document_inventory_updates', []))}份文件清单仅同步已修改说明文档的身份，逐行核对其他记录保持不变；原清单及修改前保护记录保留。没有重跑这些估计。
- 当前metadata视觉状态：{m['visual_qa']['status']}。两张PNG已查看标题、轴、图例、注释与稀疏空心点；PDF图集另记录其渲染检查。

实际运行和结果身份保存在forecast_disagreement_metadata.json；独立验证保存在forecast_disagreement_validation.json。codebook来自本次实际数据。共享函数、配置、模型系数、拟合值、标准化权重和完整支持表均保存。

## 历史与其他说明同步

此前无FE版本及其诊断执行前记录：archive/disagreement_before_quarter_horizon_fe_20261008。快照清单逐文件核验，不作为当前主入口。

Accuracy Volatility Diagnostics仍分析原始预测误差会计分解。其旧分歧季度基准已显式指向快照；运行身份重建后结果保持原始口径。不能把其共同样本原始分歧相关性当成当前FE图结果，也不能把原始平方误差分解直接用于FE标准化后的分歧。

项目AGENTS/README、模块README/规格、会议要求阅读稿/交接、诊断说明和六页图集均同步。会议转写及接收原件保持不变。教授原话与会后用户指定的具体实施规格仍明确分开。

## 执行顺序与边界

从活跃项目根目录执行：build_forecast_disagreement.py → validate_forecast_disagreement.py →更新相关说明与六页图集→渲染并查看。具体命令见模块README。重建会把主图视觉状态重置为pending，需要查看新图后记录passed。

部分季度×期限×状态组合无观测；共同分布下展示依赖可加季度效应。支持表记录零支持组合，最短期限点仍稀疏。机构名单变化不是机构FE已控制；输入沿用时点限制未重新识别。

本次沿用已存在Python环境，没有安装依赖或重构上游。实际包版本与源身份已记录；项目仍无根Git仓库或完整依赖锁，不声称已完成锁定环境下的原始数据重建。
''')
    n=r['sample'];common=r['decomposition']['current']['mean_common_share']
    def get(metric):return next(x['pearson_r'] for x in r['correlations'] if x['sample']=='common' and x['forecast_basis']=='current' and x['metric']==metric)
    (ROOT/'docs/disagreement_accuracy_volatility_handoff.md').write_text(f'''# 分歧、准确性与波动率：原始口径诊断交接

2026-10-08。该诊断回答固定效应实施前的相关性差异。当前主分歧图已采用季度time FE＋horizon FE并覆盖原入口，见docs/forecast_disagreement_fe_handoff.md。下述分解保留原始分歧，不替代当前FE曲线。

当前诊断入口：Replica of Issac‘s 2.5——Prediction influenced by volatility/Forecast Disagreement/Accuracy Volatility Diagnostics/output/diagnostic_report.html。

## 实际结果与身份

共同样本{n['rows']:,}行、{n['cells']:,}个日期×目标单元、{n['quarters']}个季度。当前与沿用预测使用同样行和单元。原始分歧与波动率的相关为{get('disagreement_mean_bp'):.6f}，平均单元RMSE为{get('mean_cell_rmse_bp'):.6f}。RMSE是均方根误差，越大代表越不准确。

平均平方误差等于总体机构预测方差加平均预测的平方误差；后一部分占{common:.6%}，季度等权、季度内单元等权。样本SD的N−1分母已校正。该会计恒等式不能将FE调整后的分歧替换进来。

2017年平均预测人民币贬值、实际升值。年份与期限敏感性已保存；低相关并不是所有期限的普遍规律。暂不包含2017年的结果仅为诊断，不建议删除。

旧分歧图、代码与配置的基准显式读取archive/disagreement_before_quarter_horizon_fe_20261008。原准确性与源面板不变；来源身份已重新核对，诊断按新历史路径实际重建，原始口径数值保持一致。既有准确性WLS只在独立诊断目录复用，没有改变原准确性结果。

本次诊断运行保护{dv['protected_files_unchanged']}个选定原文件与历史基准。逐行误差、单元会计分解、键、共同样本及相关性经另一路核对。旧执行身份完整保留在快照，不覆盖其冻结记录。

## 文件与界限

规格在模块docs/specification.md，参数在config/diagnostics.json，实际环境与输入/结果身份在output/runtime.json。validation.json与independent_validation.json区分计算核对和独立复核；图与报告视觉状态在report_metadata.json和html_inspection.json。结果权威入口为results.json、quarterly_diagnostics.csv、correlations.csv与sensitivities.csv；probe归档非权威。

这是会计分解与描述性关联，没有识别机构共同预测错误的因果机制。目标实际值沿用活跃面板，没有重建原始发布批次或补造覆盖之外实际值。原始输入及其他分析保持不变。实际环境已记录，但没有完整依赖锁或锁定环境上游重建。
''')
    print({'handoffs':'updated from saved FE and raw-diagnostic results'})

if __name__=='__main__':main()
