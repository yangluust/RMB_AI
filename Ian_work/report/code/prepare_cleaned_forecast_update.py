"""Read validated saved estimates; construct presentation views, without estimation."""
import argparse, csv, hashlib, json, platform, sys
from pathlib import Path
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parents[2]

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--config', required=True)
    args=parser.parse_args()
    config_path=ROOT/args.config
    cfg=json.loads(config_path.read_text())
    record=ROOT/cfg['record_dir'];record.mkdir(parents=True,exist_ok=True)
    source_hashes={}
    def pin(rel):
        p=ROOT/rel;source_hashes[str(rel)]=hashlib.sha256(p.read_bytes()).hexdigest();return p
    def js(rel):return json.loads(pin(rel).read_text())
    common=js(cfg['common_results']);annual=js(cfg['annual_results'])
    comparison=js(cfg['comparison_results']);paired=js(cfg['paired_results'])
    for rel in [cfg['common_results'],cfg['annual_results'],cfg['comparison_results'],cfg['paired_results']]:
        val=js(str(Path(rel).parent/'independent_validation.json'))
        assert val['status']=='passed',rel
    for rel in [cfg['style_reference'],cfg['main_paper'],cfg['protected_master']]:pin(rel)
    models={}
    for key in ['signed_raw','signed_cleaned','absolute_raw','absolute_cleaned','upward_raw','upward_cleaned_fixed','downward_raw','downward_cleaned_fixed']:
        model=comparison['models'][key];folder=Path(model['project_relative_folder'])
        rows=list(csv.DictReader(pin(folder/'coefficients.csv').open()))
        co={row['term']:{k:float(v) for k,v in row.items() if k!='term'} for row in rows}
        assert len(co)==len(rows)==8
        models[key]={'coefficients':co,'diagnostics':model['diagnostics']}
    n=common['diagnostics']['n_observations']
    assert n==annual['total_observations']==sum(x['n_observations'] for x in annual['annual_results'])
    assert comparison['base_updates']==paired['observations']==models['signed_raw']['diagnostics']['observations']==models['signed_cleaned']['diagnostics']['observations']
    assert models['signed_raw']['diagnostics']['sample_key_sha256']==models['signed_cleaned']['diagnostics']['sample_key_sha256']
    assert any(x['estimate']<0 for x in annual['annual_results'])
    assert not paired['first_stage_c_uncertainty_included']
    for t in ['z_plus_100bp','z_plus_x_volatility']:
        row=next(x for x in paired['coefficient_differences'] if x['term']==t)
        for version in ['raw','cleaned']:
            assert abs(row[version+'_estimate']-models['signed_'+version]['coefficients'][t]['estimate'])<1e-9
    data={'common':common,'annual':annual,'comparison':{k:comparison[k] for k in ['base_updates','original_up','original_down','cleaned_up','cleaned_down','raw_up_to_cleaned_down','raw_down_to_cleaned_up']},'models':models,'paired':paired}
    (record/'presentation_data.json').write_text(json.dumps(data,indent=2)+'\n')
    (record/'source_check.json').write_text(json.dumps({'checked_at_utc':datetime.now(timezone.utc).isoformat(),'source_sha256':source_hashes,'saved_independent_validations':'passed','sample_count_checks':'passed','paired_coefficient_identity':'passed','signed_sample_identity':'passed','negative_annual_c_preserved':True,'models_refitted':False,'python':sys.version,'platform':platform.platform()},indent=2)+'\n')
    print(json.dumps({'common_N':n,'paired_N':paired['observations'],'models_loaded':len(models),'sources_pinned':len(source_hashes)}))
if __name__=='__main__':main()
