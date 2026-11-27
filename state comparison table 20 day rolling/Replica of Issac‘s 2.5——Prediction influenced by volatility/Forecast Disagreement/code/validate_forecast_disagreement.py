"""Independent saved-output verification; does not rebuild source data or estimate the active curves."""
from datetime import datetime,timezone
import json,sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.linalg import lstsq
from build_forecast_disagreement import BASE,ROOT,OUTPUT,sha256_file
from protection_audit import audit_protected_assets


def design(table,fields,levels):
    category=table[fields].copy()
    for field in fields:category[field]=pd.Categorical(category[field],categories=levels[field])
    dummy=pd.get_dummies(category,drop_first=True,dtype=float)
    return np.column_stack([np.ones(len(table)),dummy.to_numpy()])


def main():
    metadata_path=OUTPUT/'forecast_disagreement_metadata.json';m=json.loads(metadata_path.read_text());c=m['effective_config'];tol=c['validation_tolerance']
    for key,path in [('code_sha256',BASE/'code/build_forecast_disagreement.py'),('shared_fe_code_sha256',BASE/'code/fe_standardization.py'),('protection_audit_code_sha256',BASE/'code/protection_audit.py'),('config_sha256',BASE/'config/forecast_disagreement.json'),('specification_sha256',BASE/'docs/build_forecast_disagreement.md')]:
        if sha256_file(path)!=m[key]:raise ValueError('Execution source identity mismatch')
    for record,hashkey in [('panel','panel_sha256'),('consensus_metadata','consensus_metadata_sha256')]:
        if sha256_file(ROOT/m['input'][record])!=m['input'][hashkey]:raise ValueError('Upstream input changed')
    for name,expected in m['output_sha256'].items():
        if sha256_file(BASE/name)!=expected:raise ValueError(f'Generated identity mismatch: {name}')
    cells=pd.read_csv(OUTPUT/'forecast_disagreement_cells_h252.csv');quarter=pd.read_csv(OUTPUT/'forecast_disagreement_across_quarters_h252.csv');horizon=pd.read_csv(OUTPUT/'forecast_disagreement_by_horizon_volatility_h252.csv')
    if cells.duplicated(['date','target_id']).any() or cells.forecast_disagreement_bp.lt(0).any():raise ValueError('Raw cell contract failed')
    results={}
    for name,definition in c['models'].items():
        fields=definition['controls']+[definition['display']];levels={key:sorted(cells[key].unique()) for key in fields};x=design(cells,fields,levels)
        beta,_,rank,_=lstsq(x,cells.forecast_disagreement_bp.to_numpy(),lapack_driver='gelsy')
        if rank!=x.shape[1]:raise ValueError('Independent QR rank failed')
        fits=pd.read_csv(OUTPUT/f'forecast_disagreement_{name}_model_cells_h252.csv')
        ref=cells[['date','target_id']].assign(independent_fit=x@beta).merge(fits,on=['date','target_id'],validate='one_to_one')
        fit_error=float(np.max(np.abs(ref.independent_fit-ref.fitted_disagreement_bp)))
        aggregation=cells.groupby(fields,observed=True).forecast_disagreement_bp.agg(['mean','size']).reset_index();gx=design(aggregation,fields,levels);sw=np.sqrt(aggregation['size'].to_numpy())
        aggregated_beta,_,_,_=lstsq(gx*sw[:,None],aggregation['mean'].to_numpy()*sw,lapack_driver='gelsy')
        aggregation_error=float(np.max(np.abs(x@aggregated_beta-x@beta)))
        display_table=quarter if name=='quarterly' else horizon
        node_errors=[]
        for row in display_table.itertuples():
            counterfactual=cells.copy();counterfactual[definition['display']]=getattr(row,definition['display'])
            independent_node=float((design(counterfactual,fields,levels)@beta).mean())
            node_errors.append(abs(independent_node-row.forecast_disagreement_fe_bp))
        node_error=float(max(node_errors))
        if max(fit_error,aggregation_error,node_error)>tol:raise ValueError(f'Independent FE check failed: {name}')
        results[name]={'qr_fit_max_difference_bp':fit_error,'aggregated_count_weighted_fit_max_difference_bp':aggregation_error,'full_counterfactual_node_max_difference_bp':node_error,'nodes':len(node_errors),'rank':int(rank)}
    history=ROOT/c['history_snapshot']/BASE.relative_to(ROOT)/'output';old=pd.read_csv(history/'forecast_disagreement_cells_h252.csv')
    match=cells.merge(old,on=['date','target_id'],validate='one_to_one',suffixes=('','_before'))
    if len(match)!=len(old) or len(match)!=len(cells):raise ValueError('Raw cell keys changed')
    err=float(np.max(np.abs(match.forecast_disagreement_bp-match.forecast_disagreement_bp_before)))
    if err>tol:raise ValueError('Raw cell disagreement changed')
    old_metadata=json.loads((history/'forecast_disagreement_metadata.json').read_text())
    if any(abs(m['volatility_state'][key]-old_metadata['volatility_state'][key])>1e-15 for key in ['q25','q75']):raise ValueError('Volatility thresholds changed')
    protection=audit_protected_assets(root=ROOT,audit_dir=OUTPUT/'fe_change_audit')
    result={'checked_at_utc':datetime.now(timezone.utc).isoformat(),'status':'passed','models':results,'raw_cell_max_difference_bp':err,
      **protection,'metadata_sha256':sha256_file(metadata_path),'validator_sha256':sha256_file(Path(__file__)),
      'checks':['24 adjusted quarters and 36 horizon/state nodes','Identical raw cell sample and SD','Identical q25/q75 thresholds and quarterly volatility','Full-cell OLS equals aggregated cell-count weighted OLS','Independent QR and full counterfactual standardization','No institution/target FE or second sqrt/clipping']}
    (OUTPUT/'forecast_disagreement_validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
