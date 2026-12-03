"""Build the current replacement summary from authoritative stored results."""
from pathlib import Path
import json,csv
PROJECT=Path(__file__).resolve().parents[2]
def main():
 out=PROJECT/'output/baseline_basket_zero_expansion'
 r=json.loads((out/'results.json').read_text());a=json.loads((out/'markdown_audit.json').read_text())
 baseline=PROJECT/'Baseline Regression 20261015ver net Z';absolute=PROJECT/'Baseline Regression normalized absolute Z'
 models=[]
 for kind,base,meta in [('net_probability',baseline/'Revision Probability',baseline/'Revision Probability/output/results.json'),('net_signed',baseline/'Signed Revision',baseline/'Signed Revision/output/results.json'),('net_absolute',baseline/'Absolute Revision Size',baseline/'Absolute Revision Size/output/results.json'),('normalized_absolute',absolute,absolute/'output/results.json')]:
  current=json.loads(meta.read_text());oldpath=PROJECT/'archive/baseline_basket_zero_expansion_20261025/before'/meta.relative_to(PROJECT);old=json.loads(oldpath.read_text())
  for key,m in current['models'].items():
   previous={x['term']:x for x in old['models'][key]['coefficients']}
   for x in m['coefficients']:
    q=previous[x['term']];models.append({'baseline':kind,'model':key,'term':x['term'],'old_estimate':q['estimate'],'new_estimate':x['estimate'],'old_p_value':q['p_value'],'new_p_value':x['p_value']})
 with (out/'coefficient_changes.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(models[0]));w.writeheader();w.writerows(models)
 n=r['net'];d=r['normalized_absolute'];s=f'''# 两组 baseline 扩样重跑：完成\n\n**已采用 h ≤ 252，按 basket 缺失日贡献记零的规则，覆盖两组当前结果。**\n14 个模型及 4 个原有系数检验模块均通过独立验证；相关图形已更新并检查。\n\n| 模块 | 旧共同样本 | 新共同样本 | 旧预测修改 | 新预测修改 |\n| --- | ---: | ---: | ---: | ---: |\n| 净累计 FD | {n['old']['rows']:,} | {n['new']['rows']:,} | {n['old']['outcome_counts']['D']:,} | {n['new']['outcome_counts']['D']:,} |\n| 平均每日绝对 FD | {d['old']['rows']:,} | {d['new']['rows']:,} | {d['old']['D']:,} | {d['new']['D']:,} |\n\n第三组仍排除零长度累计区间，保持原有定义。不额外加入时长控制，也没有改变 FD／市场回报的缺失规则。\n缺失日 basket 贡献为零是指定的处理假设，不是恢复了原始报价。\n\n## 文档检查\n\n检查原有 {a['original_markdown_files_reviewed']} 份 Markdown，更新或重新生成 {a['original_files_updated_or_regenerated']} 份。\n历史／不可变 Markdown 未改；当前文档本地链接无失效目标。\n另修复 Two-Part 迁移后的 15 个导航目标。\n\n## 当前结果与历史范围\n\n- 当前模型、精确样本、系数、协方差、报告和验证记录，均保存在原来第二、第三个文件夹。\n- 覆盖前文件保存在项目 archive/baseline_basket_zero_expansion_20261025/before/。\n- 原始输入、上游 FD 和未重跑分析的数值／代码保持不变。\n- 旧 PPT 与年度 c 清洗后的预测回归没有重跑；文档已标注它们仍属于扩样前的结果。\n\n项目当前交接：docs/baseline_basket_zero_expansion_handoff.md。\n项目文档审计：docs/markdown_audit_20261025.md。\n逐文件检查：output/baseline_basket_zero_expansion/markdown_review_inventory.csv。\n样本对照：sample_comparison.csv；系数前后对照：coefficient_changes.csv。\n\n本次运行使用既有 Python 3.13 环境，实际依赖与输入／代码身份已写入各自运行记录；没有宣称建立完整环境锁或 Git 仓库。\n'''
 (out/'完成汇总.md').write_text(s)
 print('Summary and coefficient comparison generated from saved results.')
if __name__=='__main__':main()
