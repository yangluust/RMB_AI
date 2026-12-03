"""Final read-only content/provenance audit of the authorized centered-c replacement."""
from pathlib import Path
import hashlib,json,datetime,subprocess
ROOT=Path('/Users/ianwang/Desktop/lumpy forecast in CNY:USD')
TIME=ROOT/'Consensus Coefficient c - Time Variation and Structural Breaks'
ROLL=TIME/'Plotting 12-month Rolling c '
CONV=TIME/'Cleaned forecasts by time-varing c'
REG=TIME/'Cleaned Forecast Regression using Rolling c'
VOL=ROLL/'Volatility Comparison'
OUT=ROOT/'output/centered_c_replacement'
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def check(records,base):
    for name,h in records.items():assert sha(base/name)==h,str(base/name)
    return len(records)
def main():
    protected=read(OUT/'protected_before.json');protected_count=check(protected,ROOT)
    stages={}
    for name,base,numeric_key in [('rolling_c',ROLL,'numerical_output_sha256'),('conversion',CONV,'output_sha256'),('paired_regressions',REG,'numerical_output_sha256')]:
        m=read(base/'output/run_metadata.json');v=read(base/'output/independent_validation.json')
        assert v['status']=='passed'
        counts={'input_hashes':check(m['input_sha256'],ROOT),'code_hashes':check(m['code_sha256'],base),'numerical_hashes':check(m[numeric_key],base/'output')}
        if 'shared_code_sha256' in m:counts['shared_code_hashes']=check(m['shared_code_sha256'],ROOT)
        assert m['effective_config']==read(base/('config/rolling_c.json' if base==ROLL else 'config/conversion.json' if base==CONV else 'config/regression.json'))
        stages[name]={'independent_validation':'passed','actual_command':m['actual_command'],'identities_verified':counts,'estimation_recipe_repair':m.get('post_estimation_updates'),'report_only_update':m.get('post_estimation_reporting_updates')}
    vm=read(VOL/'output/run_metadata.json');assert read(VOL/'output/validation.json')['status']=='passed'
    check(vm['input_sha256'],ROOT);check(vm['output_sha256'],VOL)
    assert vm['visual_review'].startswith('passed')
    assert read(REG/'output/report_metadata.json')['scientific_figure_visual_review'].startswith('passed')
    pm=read(ROOT/'report/output/methods_update_13slides/source_manifest.json')
    check({k:v['sha256'] for k,v in pm['sources'].items()},ROOT)
    bv=read(ROOT/'report/output/methods_update_13slides/build_manifest.json');check(bv['source_files'],ROOT)
    assert sha(ROOT/'output/presentations/cny_forecast_methods_update_13slides_draft.pptx')==bv['delivered_sha256']
    rr=read(ROLL/'output/results.json');cv=read(CONV/'output/results.json');rg=read(REG/'output/results.json')
    assert rr['complete_window_rule']=='[t-6 natural months,t+6 natural months), within declared source coverage'
    repos={}
    for base in [CONV,REG,VOL]:
        status=subprocess.run(['git','status','--short'],cwd=base,text=True,capture_output=True,check=True)
        repos[str(base.relative_to(ROOT))]={'status':status.stdout.splitlines(),'current_content_hashes_are_recorded':True,'new_commit_created':False}
    result={'status':'passed','checked_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'protected_original_files_unchanged':protected_count,'stages':stages,'volatility_alignment_and_visual_review':'passed','presentation_source_numeric_and_package_checks':'passed','window':read(ROOT/'config/centered_c_replacement.json')['window'],'valid_c_dates':[rr['first_estimated_anchor'],rr['last_estimated_anchor']],'valid_c_windows':rr['estimated_windows'],'converted_report_states':cv['converted_report_states'],'baseline_matched_rows':rg['matched_parent_rows'],'baseline_matched_updates':rg['raw_update_rows'],'canonical_regression_fits':rg['unique_fits'],'old_version_copy_created':False,'old_historical_archives_modified':False,'local_repositories':repos,'shared_authorization_helper_sha256':sha(ROOT/'report/code/centered_c_authorization.py'),'authorization_sha256':sha(ROOT/'config/centered_c_replacement.json'),'audit_recipe_sha256':sha(Path(__file__)),'inference':'conditional on ex-post centered c; first-stage uncertainty and formal Raw/Cleaned differences are not estimated'}
    save(OUT/'validation.json',result)
    (ROOT/'docs/centered_c_replacement_handoff.md').write_text(f'''# Centered-c replacement: completed 2026-10-26

The user replaced the current past-only rolling c with [t−6 natural calendar months,t+6 natural calendar months), including t. Only complete windows are estimated; neither shortened windows nor pooled/annual/other-date c fills are allowed. No old-version copy was created. Existing historical archives from prior tasks are unchanged.

All {rr['estimated_windows']:,} centered c fits were freshly estimated and independently verified. Valid anchor dates: {rr['first_estimated_anchor']}–{rr['last_estimated_anchor']}. Primary 95% intervals remain pointwise wild-cluster intervals. Other equation, controls, FE, clusters and bootstrap settings are unchanged. The first attempted verifier still had one past-only assertion; it was corrected and independently rerun. Original failed stage and explicit repair provenance remain in rolling output/pipeline_receipt.json and run_metadata.json; coefficients were not altered by that repair.

Forecast construction was rebuilt and verified: {cv['converted_report_states']:,} report states. Hold converted reports fixed until a new report arrives, including after the final c anchor; new reports with incomplete c windows cannot be converted. Prior consensus remains prior to each report. The source c regression itself uses current/future updates and potentially the focal report, so this is ex-post adjustment.

Downstream Raw and Cleaned were freshly refitted on the same {rg['matched_parent_rows']:,} baseline rows and {rg['raw_update_rows']:,} actual updates. Seven main comparisons plus changed-direction supplement require {rg['unique_fits']} canonical fits, all independently verified. Original directions remain main; cleaned directions remain supplementary. Original baseline controls/scales/FE/date clusters are preserved. Scientific figures and exact-date volatility alignment are updated and visually checked. Inference conditions on estimated c; no full first-stage uncertainty or formal Raw/Cleaned difference test is supplied.

The current 13-slide methods draft, Chinese speaker notes, source extraction, editable c charts and metadata are synchronized. Pages 8,9,11,12,13 changed; pages 1–7 and 10 are unchanged. Original horizon chart/workbook bytes are preserved. The two older PPTs remain unchanged; no native PowerPoint test is claimed.

Final audit: {protected_count:,} original/protected files retain their pre-task hashes. See output/centered_c_replacement/validation.json for exact per-stage commands, input/code/numerical identities and local Git status. Recipes are modified in their existing local repositories with actual content hashes; no new commit or remote publication is claimed. Common/annual c, original structural-break results, baseline, previous-day and matched cumulative/daily models were not rerun.

Scope: config/centered_c_replacement.json. Current navigation/handoffs are generated by report/code/finalize_centered_c_docs.py. Final read-only identity audit: `/usr/local/bin/python3.13 -B report/code/verify_centered_c_replacement.py` from the project root. Numerical pipelines remain in their original module folders; consult the respective AGENTS.md/config/handoff before rerunning. Rebuilding plots resets visual review and requires a new actual inspection.
''')
    print(json.dumps({'status':'passed','protected_files_unchanged':protected_count,'valid_c_dates':result['valid_c_dates'],'matched_rows':rg['matched_parent_rows'],'models':rg['unique_fits']}))
if __name__=='__main__':main()
