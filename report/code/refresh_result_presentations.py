"""Refresh text/landing reports from saved results without estimating models."""
from datetime import datetime, timezone
import html
import importlib.util
import json
from pathlib import Path
import shutil
import sys
from artifact_identity import current_path, digest

PROJECT = Path(__file__).resolve().parents[2]
EXTERNAL = PROJECT.parent / (PROJECT.name + ' availability audit')
ARCHIVE = PROJECT / 'archive/z_freshness_sync_20261007'
PRESET = PROJECT / '(preset)Cumulative Fixing Deviation between two adjustments'
VERSIONS = [('with_gaps','有缺口版'),('in_sample_filled','样本内残差填补版')]

def save(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')

def landing(path, outputs):
    archive = ARCHIVE / 'project' / path.relative_to(PROJECT)
    rows=[]
    for version,label in VERSIONS:
        out=outputs(version)
        m=json.loads((out / ('diagnostics.json' if (out/'diagnostics.json').exists() else 'metadata.json')).read_text())
        n=m.get('observations',m.get('sample',{}).get('common_rows'))
        rows.append(f'| {label} | {n:,} | [当前报告](<{out/"findings_CN.md"}>) |')
    text='# 修正 Z 后的当前结果入口\n\n此位置原先展示修正前的报告。原版已完整归档；当前两版结果如下。\n\n| 数据版本 | 样本行数 | 结果入口 |\n|---|---:|---|\n'+'\n'.join(rows)+f'\n\n[查看原始历史报告](<{archive}>)。历史系数文件不能当作当前结果。\n'
    if path.suffix=='.html':
        links=''.join(f'<li><a href="{html.escape(str(outputs(v)/"findings_CN.md"))}">{label}</a></li>' for v,label in VERSIONS)
        path.write_text(f'<!doctype html><html lang="zh"><meta charset="utf-8"><title>当前两版结果入口</title><body><h1>修正 Z 后的当前结果入口</h1><p>原位置的旧报告已归档。请读取以下当前版本。</p><ul>{links}</ul><p><a href="{html.escape(str(archive))}">原始历史报告</a></p></body></html>\n')
    else:
        path.write_text(text)

def external_readme():
    """Keep this entry concise; the result report owns the detailed findings."""
    return ('# 外部审计与分析\n\n'
            '[当前两版结果](output/fd_freshness_sync/results_CN.md)包含审计、回归和解释限制。\n\n'
            '运行入口：`code/run_fd_freshness_sync.py`；配置：`config/fd_freshness_sync.json`。\n\n'
            '[历史交接](</Users/ianwang/Desktop/lumpy forecast in CNY:USD/archive/z_freshness_sync_20261007/document_cleanup/archived_files/external/availability_audit_handoff.md>)已归档；当前状态以两版结果为准。\n')

def main():
    base=PROJECT/'Baseline Regression'
    sys.path.insert(0,str(base/'code'))
    import run_fd_version_reruns as driver
    record=json.loads((base/'output/fd_version_reruns/run_record.json').read_text())
    outputs=[PROJECT/rel for rel in record['outputs']]
    for out in outputs:
        p=out/'diagnostics.json';m=json.loads(p.read_text())
        m['limitations']=[x.replace('The inherited revision definition is retained; Two-Part has not been rerun.','The inherited baseline revision definition is retained. Two-Part has separately completed both FD versions.') for x in m['limitations']]
        m['presentation_maintenance']={'updated_at_utc':datetime.now(timezone.utc).isoformat(),'estimation_rerun':False,'execution_metadata_snapshot':str(ARCHIVE/'project'/p.relative_to(PROJECT)),'directory_alias':'Former preset folder name maps to the current (preset) folder; execution config/hashes are retained.'}
        save(p,m)
        driver.write_findings(output=out)
        f=out/'findings_CN.md';f.write_text(f.read_text().replace('preset：Cumulative Fixing Deviation between two adjustments',PRESET.name))
    driver.write_summary(outputs=outputs,directory=base/'output/fd_version_reruns')
    for folder in ['Revision Probability','Signed Revision','Absolute Revision Size']:
        landing(base/folder/'findings_CN.md',lambda v,f=folder:base/f/'output'/v)
    for folder in ['Revision Probability','Signed Revision','Absolute Revision Size','After Baseline Regression-- Interaction/Revision Probability controlling Z','After Baseline Regression-- Interaction/Signed Revision Size controlling V']:
        out=base/folder/'output'
        if (out/'findings_CN.md').exists():landing(out/'findings_CN.md',lambda v,o=out:o/v)
        (out/'README.md').write_text('此目录根部的系数、样本、图和运行记录是修正前历史。当前结果分别在 `with_gaps/` 和 `in_sample_filled/`；以版本目录的 `findings_CN.md` 为准。\n')
    tp=PROJECT/'Two-Part Process Validation'
    for folder,stem in [('Step 2 Common Sample Marginal Effects','step2'),('Step 3 Formal Two-Part Model','step3')]:
        root=tp/folder/'output'
        for extra in ['', 'volatility_x'] if stem=='step2' else ['']:
            old=root/extra
            for filename in ['findings_CN.md',f'{stem}_report.qmd',f'{stem}_report.html']:
                p=old/filename
                if p.exists():landing(p,lambda v,r=root,e=extra:r/v/e)
            (old/'README.md').write_text('根目录数值是修正前历史；报告入口已指向当前两版目录。原报告保存在项目 `archive/z_freshness_sync_20261007/`。\n')
    step3=tp/'Step 3 Formal Two-Part Model/output'
    shutil.copy2(step3/'with_gaps/two_part_margins_guide.pdf',step3/'two_part_margins_guide.pdf')
    (step3/'README.md').write_text('根部 `two_part_margins_guide.pdf` 现在展示修正后的有缺口版。填补版指南在 `in_sample_filled/two_part_margins_guide.pdf`。两版指南均从保存的 Step 3 结果生成，未重跑模型。原指南完整保存在项目归档。其余根部数值文件保留为历史。\n')
    result=tp/'output/fd_version_reruns/results_CN.md';t=result.read_text().split('\n当前 PDF：', 1)[0].replace('旧output根目录和旧PDF教学指南保留为历史结果。','旧 output 根目录数值保留为历史；旧 PDF 已归档，当前两版 PDF 教学指南由各版保存结果生成。');t+='\n当前 PDF：\n'+''.join(f'\n- [{label}](<{step3/v/"two_part_margins_guide.pdf"}>)' for v,label in VERSIONS)+'\n';result.write_text(t)
    # Current status replaces global pending claims; earlier stage evidence remains labelled.
    replacements={
      '当前两版回归及 FD 分布已更新；外部 availability audit 和未明确重建的报告仍未更新。':'当前两版回归、FD 分布、外部审计和项目报告已更新，见 docs/z_freshness_sync_handoff.md。',
      '当前 Baseline、Two-Part 和 FD 分布两版已完成。外部 availability audit 和未明确重建的报告尚未更新；旧 FD 分布已归档。':'当前 Baseline、Two-Part、FD 分布、外部审计和项目报告两版均已更新；旧版保留为历史。',
      '外部 availability audit、未明确重建的旧报告仍不是此次更新内容。':'本 preset 阶段未更新外部审计和旧报告；这些在后续同步阶段已处理，见 docs/z_freshness_sync_handoff.md。',
      '外部 availability audit 和未明确重建的报告仍为历史。':'外部审计和项目报告已在后续同步阶段更新；保留的旧估计已明确标为历史。',
      '其他上述历史结果保留。':'外部审计、报告和教学指南随后已更新，原版保存在历史归档。'}
    for p in list(PROJECT.joinpath('docs').glob('*handoff.md'))+[PROJECT/'KNOWN_ISSUES.md']:
        t=p.read_text()
        for old,new in replacements.items():t=t.replace(old,new)
        if p.name in ['fd_training_window_repair_handoff.md','fd_in_sample_filling_handoff.md','baseline_fd_version_rerun_handoff.md','two_part_fd_version_rerun_handoff.md']:
            t=t.replace('见 `docs/preset_freshness_update_handoff.md`。历史输出与当时运行记录保留。','见 `docs/z_freshness_sync_handoff.md`。历史输出与当时运行记录保留。')
            t=t.replace('当前入口详见 docs/preset_freshness_update_handoff.md。','当前入口详见 docs/z_freshness_sync_handoff.md。')
        p.write_text(t)
    # External historical authorized estimates retain numbers but expose an explicit history entry.
    historical=EXTERNAL/'output/remaining_work/authorized_estimation'
    (historical/'README.md').write_text('2026-10-05 的 Baseline 是修正前历史，不能用作当前结果。当前外部两版估计在 `output/fd_freshness_sync/`。Consensus Alignment 不使用 Z，其原有估计仍被当前报告读取。完整历史快照在主项目归档。\n')
    for model in ['revision_probability','signed_revision','absolute_revision_size']:
        p=historical/'baseline'/model/'findings_CN.md'
        if p.exists():
            snap=ARCHIVE/'external'/p.relative_to(EXTERNAL)
            p.write_text('# 历史结果入口\n\n此 Baseline 属于 2026-10-05 修正前版本。\n\n'+''.join(f'- [{label}当前结果](<{EXTERNAL/"output/fd_freshness_sync"/v/"baseline"/model/"findings_CN.md"}>)\n' for v,label in VERSIONS)+f'\n[原历史报告](<{snap}>)。\n')
    inputs={};rows=[]
    for v,label in VERSIONS:
        out=EXTERNAL/'output' if v=='with_gaps' else EXTERNAL/'output/in_sample_filled'
        meta=out/'availability_audit_metadata.json';m=json.loads(meta.read_text());s=m['strict_fd_availability'];inputs[f'{v}_availability']=meta
        rows.append(f"| {label} | {s['primary_risk_set_strict_fd_rows']:,} / {s['primary_risk_set_rows']:,} | {s['primary_risk_set_strict_fd_share']:.2%} | {s['all_audit_strict_fd_rows']:,} / {s['all_audit_rows']:,} |")
        for stem in ['timing_alignment_metadata.json','alignment_metadata.json','strict_fd_selection/strict_fd_selection_metadata.json','balanced_sample_bridge/balanced_sample_bridge_metadata.json','readiness_decision_memo/readiness_decision_metadata.json']:
            inputs[f'{v}_{stem}']=out/'remaining_work'/stem
        for model in ['revision_probability','signed_revision','absolute_revision_size']:
            inputs[f'{v}_{model}']=EXTERNAL/'output/fd_freshness_sync'/v/'baseline'/model/'diagnostics.json'
    table='| 数据版本 | 主要风险集可用行数 / 分母 | 比例 | 全部面板可用行数 / 分母 |\n|---|---:|---:|---:|\n'+'\n'.join(rows)
    note='# 外部审计和回归：当前两版结果\n\n两版审计链和六组 Baseline 已实际重跑；估计规格不变，结果与主项目对应版本一致。\n\n'+table+'\n\n有缺口版审计沿用 `output/`；填补版审计在 `output/in_sample_filled/`。外部回归分别在 `output/fd_freshness_sync/with_gaps/` 和 `in_sample_filled/`。\n\n缺失原因已按各连续制度段的训练期重建。兼容字段 `regime_warmup_before_first_residual` 现在表示所需累计区间内任何制度段的未填训练观测；不再只表示最早日期之前的记录。填补版字段 `has_strict_fd` 是所选填补 FD 可用性的兼容别名；实际输入与别名在配置和 metadata 中显式记录。\n\nForecast Accuracy 对照只使用审计的行键及 target/horizon 筛选，不使用 Z。两版重建筛选键与原版逐行一致，现有数值文件保持原样；没有重跑。Consensus Alignment 同样不使用 Z，现有估计保留。\n\n旧 Baseline 明确标为历史。日内先后顺序和目标覆盖限制仍在；不能据此声称因果识别。\n\n重跑入口：`code/run_fd_freshness_sync.py`，配置：`config/fd_freshness_sync.json`。执行身份见 `output/fd_freshness_sync/run_record.json`。\n'
    (EXTERNAL/'output/fd_freshness_sync/results_CN.md').write_text(note)
    (EXTERNAL/'README.md').write_text(external_readme())
    (EXTERNAL/'output/remaining_work/README.md').write_text('当前有缺口版审计链已按修正后 Z 更新。两版比较、外部回归与验证见 `../fd_freshness_sync/results_CN.md`。填补版在 `../in_sample_filled/remaining_work/`。readiness memo 已依据已获授权且完成的结果更新。\n')
    inputs['external_run_record']=EXTERNAL/'output/fd_freshness_sync/run_record.json'
    save(EXTERNAL/'output/fd_freshness_sync/current_results_metadata.json',{'input_paths':{k:str(v) for k,v in inputs.items()},'input_sha256':{k:digest(v) for k,v in inputs.items()},'estimation_rerun_by_index':False})
    print('Current text, result landing pages and external two-version index refreshed from saved results.')

if __name__=='__main__':main()
