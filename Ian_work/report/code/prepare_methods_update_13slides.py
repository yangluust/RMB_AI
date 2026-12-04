"""Read saved results only; prepare the 13-slide methods update (no estimation)."""
from pathlib import Path
import argparse, hashlib, json, platform, datetime
import pandas as pd

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--project',required=True);ap.add_argument('--output',required=True);a=ap.parse_args()
    p=Path(a.project).resolve();o=Path(a.output).resolve();o.mkdir(parents=True,exist_ok=True);sources={}
    def read(rel):
        path=p/rel;sources[rel]={'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size}
        return json.loads(path.read_text()) if path.suffix=='.json' else pd.read_csv(path)
    base='Baseline Regression 20261015ver net Z';daily='Baseline Regression previous-day (non-cunulative)'
    tm='Consensus Coefficient c - Time Variation and Structural Breaks'
    roll=tm+'/Plotting 12-month Rolling c '
    clean=tm+'/Cleaned Forecast Regression using Rolling c'
    models={'probability_overall':'Revision Probability/Overall Probability','probability_upward':'Revision Probability/Upward Probability','probability_downward':'Revision Probability/Downward Probability','signed_size':'Signed Revision','absolute_size_overall':'Absolute Revision Size/Overall Revision Size','absolute_size_upward':'Absolute Revision Size/Upward Revision Size','absolute_size_downward':'Absolute Revision Size/Downward Revision Size'}
    d={'project':str(p),'baseline_sample':read(base+'/output/sample_details.json'),'daily_sample':read(daily+'/output/sample_details.json'),'coefficients':{}}
    for version,root,prefix in [('cumulative',base,'z'),('daily',daily,'fd')]:
        d['coefficients'][version]={}
        for model,path in models.items():
            f=read(root+'/'+path+'/output/coefficients.csv');f=f.set_index('term');out={}
            for key,term in [('plus',prefix+'_plus_100bp'),('minus',prefix+'_minus_100bp'),('volatility','volatility_z')]:
                rec=f.loc[term].to_dict();scale=100 if model.startswith('probability') else 1
                out[key]={k:float(rec[k])*(scale if k in ['estimate','ci95_lower','ci95_upper','clustered_standard_error'] else 1) for k in ['estimate','ci95_lower','ci95_upper','p_value','clustered_standard_error']}
            d['coefficients'][version][model]=out
    h=read('01 Probability by Horizon/output/marginal_effect_comparison.csv');h=h[(h.model=='downward')&(h.fd_side=='plus')&(h.reference=='standardization_reference')].sort_values('horizon_bin',ascending=False)
    assert len(h)==12
    d['horizon']=h[['horizon_bin','reported_effect','reported_ci95_lower','reported_ci95_upper','p_value']].to_dict('records')
    b=read('01 Probability by Horizon/output/baseline_plot_references.csv');d['horizon_baseline']=b[(b.model=='downward')&(b.fd_side=='plus')&(b.reference=='standardization_reference')].iloc[0].to_dict()
    r=read(roll+'/output/rolling_c.csv');r=r[r.status=='estimated'];assert len(r)>0
    d['rolling_config']=read(roll+'/config/rolling_c.json');d['rolling_results']=read(roll+'/output/results.json')
    assert read(roll+'/output/independent_validation.json')['status']=='passed'
    d['conversion_results']=read(tm+'/Cleaned forecasts by time-varing c/output/results.json')
    assert read(tm+'/Cleaned forecasts by time-varing c/output/independent_validation.json')['status']=='passed'
    d['rolling']={'date':r.anchor_date.tolist(),'c':r.estimate.tolist(),'lower':r.wild_ci95_lower.tolist(),'upper':r.wild_ci95_upper.tolist(),'n':r.n_updates.astype(int).tolist()}
    v=read(roll+'/Volatility Comparison/output/matched_daily_series.csv');assert v.paired_available.all() and len(v)==len(r)
    assert v.date.tolist()==r.anchor_date.tolist()
    d['volatility']=v.volatility_bp.tolist();d['volatility_results']=read(roll+'/Volatility Comparison/output/results.json')
    d['breaks']=read(tm+'/Structural Break Tests for c/output/results.json')
    bm=read(tm+'/Structural Break Tests for c/output/run_metadata.json')
    bv=read(tm+'/Structural Break Tests for c/output/independent_validation.json')
    bc=read(tm+'/Structural Break Tests for c/config/breaks.json')
    assert bv['status']=='passed' and bm['config']==bc
    break_source=p/bc['source_module']/bc['source_sample']
    assert hashlib.sha256(break_source.read_bytes()).hexdigest()==bm['source_sample_sha256']
    for rel,want in bm['recipe_sha256_at_completed_run'].items():
        assert hashlib.sha256((p/tm/'Structural Break Tests for c'/rel).read_bytes()).hexdigest()==want,rel
    d['break_provenance']={'last_completed_at_utc':bm['completed_at_utc'],'source_sample_sha256':bm['source_sample_sha256'],'source_rows':bv['source_rows'],'independent_validation':bv['status'],'current_recipe_and_source_unchanged':True,'uses_rolling_c_as_input':False,'reestimated_for_centered_window':False,'reason':'Breaks are estimated on the unchanged original forecast-level equation sample; changing the rolling-c window changes the display series, not the break-search inputs.'}
    f=read(clean+'/output/coefficient_comparison.csv');d['cleaned_coefficients']={}
    for version in ['raw','cleaned_original']:
        z=f[(f.model_id==version+'__signed_size')&(f.term=='z_plus_100bp')];assert len(z)==1
        d['cleaned_coefficients'][version]=z.iloc[0][['estimate','ci95_lower','ci95_upper','p_value','observations']].to_dict()
    d['cleaned_results']=read(clean+'/output/results.json')
    for rel in [base+'/config/common.json',daily+'/config/design.json','Cleaned forecast showing real belief/Consensus Coefficient c Estimation/config/consensus_regression.json',roll+'/config/rolling_c.json',tm+'/Structural Break Tests for c/config/breaks.json',tm+'/Cleaned forecasts by time-varing c/config/conversion.json',clean+'/config/regression.json']:
        read(rel)
    matched='Cumulative vs Previous-day — Common Sample'
    verification=read(matched+'/output/independent_validation.json')
    assert verification['status']=='passed' and len(verification['explicit_dummy_models'])==14
    matched_config=read(matched+'/config/design.json')
    matched_meta=read(matched+'/output/run_metadata.json')
    for field,root in [('source_sha256',p),('code_sha256',p/matched),('numerical_output_sha256',p/matched)]:
        for rel,want in matched_meta[field].items():
            assert hashlib.sha256((root/rel).read_bytes()).hexdigest()==want,rel
    d['matched_sample']=read(matched+'/output/sample_details.json')
    assert d['matched_sample']['common_rows']==matched_config['expected_parent_rows']
    d['matched_coefficients']={}
    d['matched_sources']=[matched+'/output/sample_details.json',matched+'/output/results.json',matched+'/output/independent_validation.json',matched+'/config/design.json']
    read(matched+'/output/results.json')
    for version,folder,prefix in [('cumulative','Cumulative','z'),('daily','Previous-day','fd')]:
        d['matched_coefficients'][version]={}
        for model in models:
            rel=matched+'/'+folder+'/'+model+'/output/coefficients.csv';d['matched_sources'].append(rel)
            f=read(rel).set_index('term');assert f.index.is_unique;out={}
            for key,term in [('plus',prefix+'_plus_100bp'),('minus',prefix+'_minus_100bp'),('volatility','volatility_z')]:
                rec=f.loc[term].to_dict();scale=100 if model.startswith('probability') else 1
                out[key]={k:float(rec[k])*(scale if k in ['estimate','ci95_lower','ci95_upper','clustered_standard_error'] else 1) for k in ['estimate','ci95_lower','ci95_upper','p_value','clustered_standard_error']}
            d['matched_coefficients'][version][model]=out
    d['source_paths']=list(sources)
    (o/'slide_data.json').write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False))
    protected=['output/presentations/fd_research_presentation.pptx','output/presentations/cleaned_forecast_research_update.pptx']
    for rel in protected:
        f=p/rel
        if f.exists():sources[rel]={'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'role':'protected existing presentation'}
    manifest={'created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'purpose':'13-slide methods update with matched-sample pages 2–5 and centered-c pages 8,9,11–13; this extraction reads saved verified results only','source_project':str(p),'python':platform.python_version(),'pandas':pd.__version__,'code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'sources':sources,'checks':{'baseline_rows':d['baseline_sample']['rows'],'daily_rows':d['daily_sample']['rows'],'matched_rows':d['matched_sample']['common_rows'],'matched_updates':d['matched_sample']['counts']['D'],'matched_fits_verified':14,'horizon_groups':len(h),'rolling_dates':len(r),'same_date_c_volatility':True,'no_estimations_run':True}}
    (o/'source_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
    print(json.dumps(manifest['checks']))
if __name__=='__main__':main()
