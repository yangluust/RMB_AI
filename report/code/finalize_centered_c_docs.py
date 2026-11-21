"""Refresh current navigation and handoffs from validated centered-c results.

No estimator, raw-input write, old-version copy, or historical-manifest repinning.
"""
from pathlib import Path
import json

ROOT = Path('/Users/ianwang/Desktop/lumpy forecast in CNY:USD')
TIME = ROOT/'Consensus Coefficient c - Time Variation and Structural Breaks'
ROLL = TIME/'Plotting 12-month Rolling c '
CONV = TIME/'Cleaned forecasts by time-varing c'
REG = TIME/'Cleaned Forecast Regression using Rolling c'
VOL = ROLL/'Volatility Comparison'

def read(p): return json.loads(p.read_text())
def replace(p, old, new):
    text=p.read_text()
    if old in text: p.write_text(text.replace(old,new))
    elif new not in text: raise AssertionError((p,old))
def main():
    rr=read(ROLL/'output/results.json');cv=read(CONV/'output/results.json');rg=read(REG/'output/results.json');vr=read(VOL/'output/results.json')
    for m in [ROLL,CONV,REG]: assert read(m/'output/independent_validation.json')['status']=='passed'
    assert rr['includes_anchor_day'] and rr['uses_future_observations']
    rule='Complete centered windows [t−6 natural calendar months, t+6 natural calendar months), including t; no shorter edge windows or pooled/annual/other-anchor c fallback. This is ex-post estimation using current and future observations, potentially the focal report itself.'
    replace(TIME/'AGENTS.md','Full past-12-calendar-month windows exclude their anchor date and use the same dates for all institutions.',rule+' All institutions use the same date window.')
    replace(TIME/'AGENTS.md','Use exact own-report past-12-natural-month c with no first-year/pooled/annual/future fallback.','Use exact own-report centered c with complete windows and no pooled/annual/other-anchor fallback.')
    replace(TIME/'AGENTS.md','This is forecast construction only, with no downstream fit or old-result replacement.','This module only constructs forecasts; its current outputs are replaced under the 2026-10-26 authorization, followed by the separately owned downstream fits.')
    replace(TIME/'AGENTS.md','Preserve all old project inputs, outputs and skill files.','Preserve original inputs, common/annual c, structural-break results and skill files. The 2026-10-26 user authorization replaces only current centered-c diagnostics, conversion, downstream fits and their reports; create no old-version copy.')
    replace(TIME/'README.md','estimate c from full past-12-calendar-month windows, excluding the anchor date','estimate c from complete centered windows, six natural months before and after the anchor, including the anchor')
    replace(TIME/'README.md','It excludes unavailable early c','It excludes unavailable early and late centered c')
    replace(TIME/'README.md','no old source, conversion or baseline was replaced.','current rolling-c, conversion and comparison outputs were replaced under explicit user authorization; original sources, annual c, baseline and structural-break estimates were preserved.')
    # Replace durable ownership paragraphs, retaining unrelated rules and historical sources.
    text=(ROOT/'AGENTS.md').read_text();lines=text.splitlines()
    for i,line in enumerate(lines):
        if line.startswith('- Rolling c diagnostic ('):
            lines[i]=f'- Rolling c diagnostic (2026-10-26): `Consensus Coefficient c - Time Variation and Structural Breaks/Plotting 12-month Rolling c ` (keep its trailing ASCII space) owns current centered c, pointwise 95% wild-cluster confidence sets and window update counts. {rule} The original level equation, prior raw arithmetic consensus, spot/2Y-gap/DXY/VIX controls, institution/year/horizon FE, year×horizon clusters and bootstrap settings are unchanged. All {rr["estimated_windows"]:,} complete windows were freshly fitted and independently checked. Effective anchors: {rr["first_estimated_anchor"]}–{rr["last_estimated_anchor"]}. Read its AGENTS.md, specification, config and handoff. Run `/usr/local/bin/python3.13 -B code/run_pipeline.py --config config/rolling_c.json --replace-generated` from that module. Overlapping windows give pointwise intervals, not formal break dates. Original common/annual c and original structural-break results remain protected. Its Volatility Comparison child uses exact same-date anchors, including no-update dates, and unchanged baseline 20-day/lag-one volatility; correlation is descriptive only. No root environment/Git migration is claimed.'
        elif line.startswith('- Rolling-c forecast conversion ('):
            lines[i]=f'- Rolling-c forecast conversion (2026-10-26): `Consensus Coefficient c - Time Variation and Structural Breaks/Cleaned forecasts by time-varing c/` owns verified report-level centered-c adjustments, frozen daily holdings and paired raw revisions. {rule} Each endpoint uses its own report-date c and prior raw same-target consensus. Freeze transformed reports while held; do not re-clean them as c changes. Already converted old reports may remain held after the last valid c anchor; do not assign their c to a new report. Retain sign reversals and first/outside-horizon base extrapolation flags. Current outputs were replaced in place without an old-version copy. Read its AGENTS.md, SPECIFICATION.md, config/conversion.json and docs/handoff.md. Entry: `/usr/local/bin/python3.13 -B code/run_pipeline.py --config config/conversion.json`; config explicitly authorizes replacement. Original raw/consensus/common/annual/break sources remain protected. Conversion is not identified causal private belief or full two-stage inference.'
        elif line.startswith('- Rolling-c cleaned regressions ('):
            lines[i]=f'- Rolling-c cleaned regressions (2026-10-26): `Consensus Coefficient c - Time Variation and Structural Breaks/Cleaned Forecast Regression using Rolling c/` owns freshly refitted seven paired Raw/Cleaned comparisons and confirmed own-cleaned-direction supplement using centered c. The current expanded net parent intersects positive current/prior frozen cleaned levels: {rg["matched_parent_rows"]:,} rows and {rg["raw_update_rows"]:,} updates. Refit Raw on the same keys. Main keeps original report D/Du/Dd and directional size subsets; supplement uses cleaned signs, with the same risk denominator for probabilities. Preserve model-specific signed/absolute market/basket controls, volatility scaling, full-source effect references, institution/quarter/horizon FE, date-cluster legacy CR1/t inference and h<=252. All {rg["unique_fits"]} canonical fits were independently verified. Inference conditions on saved ex-post c and excludes first-stage uncertainty; formal Raw/Cleaned difference and causal private-belief claims remain unavailable. Read the module instructions/specification/config/handoff. Entry: `/usr/local/bin/python3.13 -B code/run_pipeline.py --config config/regression.json`; explicit current replacement is configured. Original baseline/common/annual/break results remain unchanged. The 13-slide methods draft and Chinese notes consume these saved results.'
    (ROOT/'AGENTS.md').write_text('\n'.join(lines)+'\n')
    for p in [ROOT/'README.md',ROOT/'docs/README.md']:
        replace(p,'过去12自然月滚动 c','居中12自然月 c')
        text=p.read_text().replace('完整过去12个月、不含当日','前后各6个自然月、包含当日，只估计完整窗口').replace('完整历史窗口，不含当日。','前后各6个自然月，包含当日；首尾不足完整窗口不估计，不补其他 c。')
        p.write_text(text)
    p=ROOT/'docs/new_recording2_completion_audit.md'
    replace(p,'按会后确认的过去12个自然月、不含当日估计，共同日期窗口，保存c、95%区间和有效修改数。居中窗口与过去一年当时未定案，现行后向窗口是会后确认的选择。','按2026-10-26最新会后决定，使用前后各6个自然月、包含当日的完整窗口；首尾不足不估计、不补共同 c。已重新估计并保存 c、95%逐点区间和有效修改数。这是使用未来观测的事后估计。')
    replace(p,'会后已选择过去12个自然月、不含当日的滚动方案。','最新会后决定改为前后各6个自然月、含当日、仅完整窗口；旧后向版本已被覆盖。')
    p=CONV/'docs/column_aliases.md'
    replace(p,'whether all prior 12 calendar months are covered','whether the full centered ±6-calendar-month window is covered')
    replace(ROLL/'README.md','Canonical source facts and old results remain unchanged. Full-history dates are required; early partial windows remain flagged without estimates.','Canonical source facts and common/annual/break results remain unchanged. Current rolling outputs were replaced in place; both early and late incomplete windows remain flagged without estimates.')
    replace(CONV/'README.md','An existing result destination is refused.','Current config explicitly authorizes replacing the existing generated result destination without creating an old-version copy.')
    replace(CONV/'README.md','Raw facts, annual-c conversions, c plots, breakpoint analyses, baselines and presentations remain unchanged.','Raw facts, annual-c conversions, breakpoint analyses and baselines remain unchanged. Centered c, this conversion, separately owned downstream fits and the 13-slide draft were updated under the current authorization.')
    replace(REG/'README.md','Existing results are refused.','Current config explicitly authorizes replacing existing generated fits without an old-version copy.')
    replace(REG/'README.md','All are new analysis outputs. Original raw, common/annual/rolling/break/conversion and baseline files remain unchanged.','These are replaced current analysis outputs using newly estimated centered c and reconstructed conversion. Original raw, common/annual c, break and baseline files remain unchanged.')
    replace(REG/'REGRESSION_SPECIFICATION.md','There is no pooled/annual/future-c fallback','There is no pooled/annual/other-anchor or partial-window c fallback')
    replace(REG/'REGRESSION_SPECIFICATION.md','Old c/converted/annual/baseline files remain protected.','Common/annual c, raw and baseline files remain protected. The current rolling-c/conversion/fits are replaced only under the explicit 2026-10-26 authorization.')
    (CONV/'docs/handoff.md').write_text(f'''# Centered-c forecast construction: current handoff

Updated 2026-10-26. Current outputs were reconstructed and independently verified under explicit overwrite authorization. No old-version copy was created.

{rule}

Read SPECIFICATION.md, config/conversion.json and output/results.json. This stage converted {cv['converted_report_states']:,} of {cv['requested_report_states']:,} requested report states and {cv['cleaned_daily_observations']:,} daily holdings. Convertible report dates are {cv['first_cleaned_report_date']}–{cv['last_cleaned_report_date']}. The original c-source universe retains {cv['paired_cleaned_updates']:,} two-endpoint revision pairs and {cv['paired_update_sign_reversals']:,} sign reversals; these counts are distinct from the baseline matched-regression cohort.

Both endpoints use their own report-date c and prior raw same-target consensus. Prior consensus is still from the preceding fixing day; it does not use future consensus. Hold each already-cleaned report fixed until it changes. This allows old converted reports to persist after the last c anchor, without filling c for a new report. Retain original event and first/outside-horizon-base flags, with no FD/basket selection here.

Independent reconstruction, timing, endpoint lineage, inverse-mixture and log-revision checks passed. See output/independent_validation.json and run_metadata.json for actual numerical tolerances, inputs, code, runtime and invocation. This module does not fit downstream models. The sibling regression module has separately rerun them. Standard errors do not propagate first-stage uncertainty; conversion is ex-post adjustment, not identified private belief.

Entry: `/usr/local/bin/python3.13 -B code/run_pipeline.py --config config/conversion.json`. Current config authorizes replacement. Original sources and annual/common c remain unchanged. The former generic status label `unavailable_full_history_c` now denotes incomplete centered-window coverage at either end; consult the anchor bounds and rolling status for the reason.
''')
    (REG/'docs/handoff.md').write_text(f'''# Seven centered-c cleaned regression comparisons: current handoff

Updated 2026-10-26. All current estimates were replaced in place without an old-version copy. {rg['unique_fits']} canonical fits passed independent explicit-dummy OLS and date-cluster covariance checks. This includes 14 main fits and four changed supplement fits.

The current expanded net baseline has {rg['source_parent_rows']:,} parent rows. Valid positive current/prior frozen cleaned levels leave {rg['matched_parent_rows']:,} rows and {rg['raw_update_rows']:,} raw updates; {rg['excluded_source_rows']:,} parent rows are unavailable. Raw directions: {rg['raw_up_rows']:,} up, {rg['raw_down_rows']:,} down. Cleaned directions: {rg['cleaned_up_rows']:,} up, {rg['cleaned_down_rows']:,} down. All {rg['direction_reversals']:,} reversals remain. Daily risk dates span {rg['first_date']}–{rg['last_date']}; already converted held reports explain coverage after the last centered-c anchor.

{rule}

Main tables keep original report events/directions and original directional size subsets. Main probability outcomes therefore remain unchanged; only the prior-level control becomes cleaned. Supplement probabilities reclassify cleaned signs on the same full denominator; supplementary magnitude groups use own signs and may change composition. Raw models are refitted on the exact main matched keys, not copied from full-baseline tables.

Preserve h<=252, signed net FD split, missing-daily-basket zero contribution, strict FD/market intervals, original volatility standardization and full-source effect references. Institution/quarter/horizon FE and legacy date-cluster CR1/t remain unchanged. Signed size uses signed market/basket; other families use absolute controls. No c refit or upstream interval reconstruction occurs inside this module.

Six semantic tests passed, all 18 independent fits passed, and all 144 joint FD effects passed. Both regenerated main and supplement scientific figures were inspected with the centered/ex-post captions. See output/independent_validation.json, run_metadata.json, report_metadata.json and pipeline_receipt.json for executed commands, exact identities and tolerances. A reporting-only caption update is explicitly recorded after estimation; numeric outputs were unchanged by that update.

Inference conditions on saved centered c and does not propagate first-stage uncertainty, test Raw/Cleaned coefficient differences or identify causal private belief. Current and future observations, potentially the focal report, enter c estimation. Main and supplement views share canonical model outputs under output/models/. Entry: `/usr/local/bin/python3.13 -B code/run_pipeline.py --config config/regression.json`; config explicitly authorizes replacing current generated fits. Original baseline, common/annual c and structural-break results remain unchanged.
''')
    (VOL/'docs/handoff.md').write_text(f'''# Centered c and volatility: current handoff

Updated 2026-10-26. Regenerated from verified saved centered-c estimates; this child ran no estimator. Current figure and report overwrite the previous comparison.

There are {vr['paired_dates']:,} exact same-date pairs, {vr['first_paired_date']}–{vr['last_paired_date']}; no valid c date lacks volatility. {vr['paired_dates_without_c_sample_updates']:,} paired anchors have no current c-source update and remain included. {rule}

Use unchanged baseline 20-fixing-day FX volatility with its stored one-fixing-day lag, scaled to log basis points. No additional lag, averaging, interpolation or carry-forward. The two panels align anchor dates, not equal information availability: c uses future observations. Descriptive Pearson r={vr['pearson_descriptive_r']:.6f}; no independent-day p-value or causal interpretation.

Exact keys, source values, original confidence bounds and counts passed independent checks. The final scientific PNG was inspected and its receipt updated. Entry: `/usr/local/bin/python3.13 -B code/build_comparison.py --config config/comparison.json --export-dir <delivery-directory>`. Read output/results.json, validation.json and run_metadata.json. Preserve the parent directory's trailing space and original volatility source.
''')
    p=ROOT/'report/README.md';replace(p,'第2–5页已改为累计／单日共同样本结果，末页完成状态与讲稿同步；其余保留既有 baseline、期限分组和 c 分析。','第2–5页使用累计／单日共同样本结果；第8、9、11、12、13页及中文讲稿已同步居中 c、重建清洗预测和新共同样本回归。')
    replace(p,'嵌入式图表的原 XML、关联关系和工作簿由 `code/preserve_embedded_presentation_charts.py` 保留。','未改变的图表保留原 XML、关联关系和工作簿；本次四张 c 图按新的权威结果生成可编辑数据快照，不恢复旧图。')
    print('Updated current navigation and handoffs from verified centered results.')

if __name__=='__main__': main()
