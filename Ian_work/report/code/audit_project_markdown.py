"""Review every original project Markdown file, preserving frozen evidence."""
from pathlib import Path
import csv,hashlib,json,re,urllib.parse
PROJECT=Path(__file__).resolve().parents[2]
ARC=PROJECT/'archive/baseline_basket_zero_expansion_20261025'
OUT=PROJECT/'output/baseline_basket_zero_expansion'
FROZEN={'archive','appendix','audit','execution_source','history','authorized_revisions','snapshot','project_before','navigation_before','recipe_snapshots'}
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def frozen(p):return any(x in FROZEN or x.startswith('before_') or x.endswith('_before') for x in p.parts) or '_before' in p.stem or p.parts[0] in ['input','reference','.pytest_cache']
def main():
 original=json.loads((ARC/'markdown_inventory_before.json').read_text());records=[];broken=[];frozen_changed=[]
 for r in original:
  rel=Path(r['path']);p=PROJECT/rel
  assert p.is_file(),str(p)
  s=p.read_text(errors='replace');digest=sha(p);hist=frozen(rel);changed=digest!=r['sha256']
  if hist:
   status='preserved_historical_or_immutable'
   if changed:frozen_changed.append(str(rel))
  elif changed:status='updated_or_regenerated'
  elif p.name in ['RESULTS.md','findings_CN.md','diagnostic_report.md'] or rel.parts[0] in ['input','reference'] or 'meeting_review_20261008' in rel.parts:status='retained_original_run_or_research_evidence'
  else:status='reviewed_no_relevant_change_needed'
  # Content checks cover threshold, missing policy, sample identity, paths and stage wording.
  terms={k:bool(re.search(v,s,re.I)) for k,v in {'mentions_basket':r'basket|篮子','mentions_baseline':r'baseline|基准回归','mentions_horizon':r'horizon|252|期限','old_parent_count':r'163,?419','fixed_original_update_cohort':r'3,?172','stage_or_archive_wording':r'histor|snapshot|archive|原样本|旧|历史|阶段'}.items()}
  records.append({'path':str(rel),'classification':status,'changed':changed,'before_sha256':r['sha256'],'after_sha256':digest,'bytes':p.stat().st_size,**terms})
  if hist:continue
  for m in re.finditer(r'\[[^\]]*\]\((?:<([^>]+)>|([^\s)]+))\)',s):
   target=m.group(1) or m.group(2)
   if target.startswith(('#','http:','https:','mailto:','codex:','data:')):continue
   name=urllib.parse.unquote(target.split('#')[0])
   if not name:continue
   q=Path(name);q=q if q.is_absolute() else p.parent/q
   if not q.exists():broken.append({'file':str(rel),'target':target})
 assert not frozen_changed,frozen_changed
 assert not broken,broken
 with (OUT/'markdown_review_inventory.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
 counts={key:sum(x['classification']==key for x in records) for key in sorted(set(x['classification'] for x in records))}
 snapshot_indexed=[]
 for p in PROJECT.rglob('*.md'):
  if any(x in p.parts for x in ['node_modules','.venv','.git','__pycache__']):continue
  snapshot_indexed.append(str(p.relative_to(PROJECT)))
 audit={'original_markdown_files_reviewed':len(records),'original_files_updated_or_regenerated':counts.get('updated_or_regenerated',0),'classifications':counts,'historical_or_immutable_markdown_changed':0,'broken_current_local_markdown_links':len(broken),'final_markdown_files_including_new_archive_copies':len(snapshot_indexed),'new_archive_copies_are_not_new_research_documents':True,'method':'Read every original Markdown file, classify stage/ownership, scan relevant definitions/counts/paths, inspect local link targets, compare exact before/after bytes; focused semantic corrections and model-driven report regeneration. This is not a claim that every historical command was rerun.'}
 (OUT/'markdown_audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2))
 text=f'''# 全项目 Markdown 检查：2026-10-25\n\n已读取并分类检查项目原有 **{len(records)} 份 Markdown**，其中 **{audit['original_files_updated_or_regenerated']} 份已更新或从新结果重新生成**。\n历史快照、不可变输入与受保护的历史 Markdown 均保留原文。逐文件前后身份与处理分类见\n`output/baseline_basket_zero_expansion/markdown_review_inventory.csv`。\n\n## 检查范围与方法\n\n逐文件检查样本阈值、basket 缺失规则、模型／样本身份、目录路径、阶段性描述和本地 Markdown 链接。\n这是分类与静态检查加针对性语义修正，不表示重跑了项目全部历史命令或重建了旧 PPT。\n新增覆盖前快照中的重复副本被列为历史文件，不计作额外完成的研究文档。\n\n## 本次更新\n\n- 两个当前 baseline 的规则、规格、样本数、生成结果与运行／验证说明；h ≤ 252，basket 缺失日贡献为零。\n- 项目 AGENTS、README、文档索引、当前交接和已知问题，清除早先“本次仅 Markdown”与旧样本不变的现状表述。\n- 现有 PPT 交接注明仍为扩样前展示，没有把旧 slide 数字当成新估计。\n- 年度 c 清洗回归及 Raw/Cleaned 比较明确保留原始 3,172 个修改事件，没有静默扩样。\n- 修复 Two-Part 迁移后的 15 个失效导航目标，涉及 4 份 Markdown；没有修改旧分析的科学数值。\n- 原有生成报告从权威新结果重新生成；历史结果与执行快照不手改。\n\n## 检查结果\n\n| 原有文档分类 | 文件数 |\n| --- | ---: |\n'''
 for name,n in counts.items():text+=f'| {name} | {n} |\n'
 text+='''\n当前文档本地链接检查：未发现失效目标。历史快照／不可变 Markdown 字节检查：未改变。\n旧目录脚本问题、缺失上游篮子报价、环境未完整锁定等原有局限仍如实记录，未因文档更新宣称解决。\n\n最新估计和完整执行证据见 [扩样交接](baseline_basket_zero_expansion_handoff.md)。\n'''
 (PROJECT/'docs/markdown_audit_20261025.md').write_text(text)
 print(json.dumps(audit,ensure_ascii=False))
if __name__=='__main__':main()
