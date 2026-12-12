#!/usr/bin/env python3
"""Independently reconcile saved row errors, cell accounting and result identities."""
import json
from datetime import datetime, timezone
import numpy as np
import pandas as pd
from run_diagnostics import BASE, ROOT, digest

def verify():
    out=BASE/'output';runtime=json.loads((out/'runtime.json').read_text())
    for name,expected in runtime['output_sha256'].items():
        if digest(out/name)!=expected:raise ValueError(f'Stale or changed result: {name}')
    for record in runtime['inputs'].values():
        if digest(ROOT/record['path'])!=record['sha256']:raise ValueError('Diagnostic input changed')
    for name,expected in json.loads((out/'protection_before.json').read_text()).items():
        if digest(ROOT/name)!=expected:raise ValueError(f'Protected asset changed: {name}')
    for name,key in [('code/run_diagnostics.py','code_sha256'),('config/diagnostics.json','config_sha256'),('docs/specification.md','specification_sha256')]:
        if digest(BASE/name)!=runtime[key]:raise ValueError(f'Execution identity changed: {name}')
    obs=pd.read_csv(out/'common_observations.csv.gz');cells=pd.read_csv(out/'common_cells.csv')
    q=pd.read_csv(out/'quarterly_diagnostics.csv');corr=pd.read_csv(out/'correlations.csv')
    membership=pd.read_csv(out/'sample_membership.csv.gz')
    keys=['date','company','target_id'];cell_keys=['date','target_id']
    if obs.duplicated(keys).any():raise ValueError('Nonunique observation keys')
    retained=membership[membership.is_common_sample][keys]
    if len(retained)!=len(obs) or len(obs.merge(retained,on=keys,validate='one_to_one'))!=len(obs):raise ValueError('Common row membership mismatch')
    scale=runtime['effective_config']['bp_per_log_unit'];tol=runtime['effective_config']['identity_absolute_tolerance_bp2']
    checks={}
    for basis,col in [('current','forecast_log'),('inherited','forecast_log_lag1')]:
        f=obs[col].to_numpy()*scale;y=np.log(obs.target_level_usdcny.to_numpy())*scale
        z=obs[cell_keys].copy();z['f']=f;z['y']=y;z['e']=y-f;z['se']=z.e**2
        independent=z.groupby(cell_keys).agg(n=('f','size'),mean_f=('f','mean'),actual=('y','first'),mse=('se','mean'),sd=('f','std')).reset_index()
        saved=cells[cells.forecast_basis.eq(basis)]
        joined=independent.merge(saved,on=cell_keys,validate='one_to_one')
        if len(joined)!=len(saved):raise ValueError('Cell foreign key coverage mismatch')
        variance=joined.sd**2*(joined.n-1)/joined.n;common=(joined.actual-joined.mean_f)**2
        errors={'mse':float(np.max(np.abs(joined.mse-joined.mse_bp2))),
                'dispersion_variance':float(np.max(np.abs(variance-joined.dispersion_variance_bp2))),
                'common_squared_error':float(np.max(np.abs(common-joined.common_squared_error_bp2))),
                'direct_identity':float(np.max(np.abs(joined.mse-variance-common)))}
        if max(errors.values())>tol:raise ValueError(f'Independent full-row check failed: {errors}')
        for row in corr[corr['sample'].eq('common') & corr.forecast_basis.eq(basis)].itertuples():
            t=q[q.forecast_basis.eq(basis)]
            if abs(t[row.metric].corr(t.volatility_bp)-row.pearson_r)>1e-12:raise ValueError('Correlation mismatch')
        checks[basis]={'full_rows_recomputed':len(obs),'cells_reconciled':len(joined),'max_errors_bp2':errors}
    # Direct numerical illustration: actual 4, forecasts -3 and +3.
    simple_forecasts=np.array([-3.,3.]);actual=4.
    mse=float(np.mean((actual-simple_forecasts)**2));variance=float(np.mean((simple_forecasts-simple_forecasts.mean())**2));common=float((actual-simple_forecasts.mean())**2)
    if (mse,variance,common)!=(25.,9.,16.):raise ValueError('Synthetic accounting check failed')
    result={'checked_at_utc':datetime.now(timezone.utc).isoformat(),'status':'passed','checks':checks,
            'synthetic_example':{'mse':mse,'population_variance':variance,'mean_forecast_squared_error':common},
            'protected_asset_count':len(json.loads((out/'protection_before.json').read_text())),
            'runtime_sha256':digest(out/'runtime.json'),'verifier_sha256':digest(BASE/'code/verify_diagnostics.py')}
    (out/'independent_validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return result

if __name__=='__main__':verify()
