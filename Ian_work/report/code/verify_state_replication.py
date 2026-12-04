"""Read-only independent verification, including consensus slopes and clustered covariance."""
from pathlib import Path
import argparse
import json
import sys
import numpy as np
import pandas as pd
from scipy import linalg, sparse, stats

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'report/code'))
from state_replication import digest, independent_window_check, independent_model_checks, json_write
from artifact_identity import execution_source


def consensus_reference(base):
    folder=base/'Consensus Alignment/output'
    sample=pd.read_csv(folder/'sample.csv.gz')
    n=len(sample);parts=[sparse.csr_matrix(np.ones((n,1)))];terms=['Intercept']
    for col in ['company','quarter','horizon_state']:
        levels=([f'{h:02d}_{s}' for h in range(1,13) for s in ['low','mid','high']]
                if col=='horizon_state' else sorted(sample[col].unique()))
        codes=pd.Categorical(sample[col],categories=levels).codes
        block=sparse.csr_matrix((np.ones(n),(np.arange(n),codes)),shape=(n,len(levels)))
        parts.append(block[:,1:]);terms.extend(f'{col}[{v}]' for v in levels[1:])
    levels=[f'{h:02d}_{s}' for h in range(1,13) for s in ['low','mid','high']]
    codes=pd.Categorical(sample.horizon_state,categories=levels).codes
    slopes=sparse.csr_matrix((sample.g_100bp.to_numpy(),(np.arange(n),codes)),shape=(n,len(levels)))
    parts.append(slopes);terms.extend(f'g_100bp[{v}]' for v in levels)
    x=sparse.hstack(parts,format='csr');gram=(x.T@x).toarray()
    bread=linalg.inv(gram);date_codes,dates=pd.factorize(sample.date,sort=True);g=len(dates);k=x.shape[1]
    records=[]
    for direction in ['upward','downward']:
        y=sample[direction].to_numpy(float)
        beta=linalg.solve(gram,np.asarray(x.T@y).ravel(),assume_a='pos')
        resid=y-x@beta
        # Independently aggregate group scores by date, without the source cluster-matrix multiplication.
        cluster_scores=np.zeros((g,k));coo=x.tocoo()
        np.add.at(cluster_scores,(date_codes[coo.row],coo.col),coo.data*resid[coo.row])
        covariance=bread@(cluster_scores.T@cluster_scores)@bread*(g/(g-1))*((n-1)/(n-k))
        saved=pd.read_csv(folder/f'consensus_{direction}_horizon_coefficients.csv').set_index('term').loc[terms]
        saved_cov=pd.read_csv(folder/f'consensus_{direction}_horizon_covariance.csv').set_index('term').loc[terms,terms]
        beta_error=float(np.max(np.abs(saved.coefficient-beta)))
        cov_error=float(np.max(np.abs(saved_cov.to_numpy()-covariance)))
        np.testing.assert_allclose(saved.coefficient,beta,rtol=1e-7,atol=1e-8)
        np.testing.assert_allclose(saved_cov,covariance,rtol=1e-5,atol=1e-9)
        display=pd.read_csv(folder/f'consensus_{direction}_effect_by_horizon_state_h252.csv')
        slope_indices=[terms.index(f'g_100bp[{int(row.horizon_month_21d):02d}_{row.state}]') for row in display.itertuples()]
        se=np.sqrt(np.diag(covariance)[slope_indices]);b=beta[slope_indices];critical=stats.t.ppf(.975,g-1)
        np.testing.assert_allclose(display.beta,b,atol=1e-8)
        np.testing.assert_allclose(display.clustered_se,se,rtol=1e-6,atol=1e-8)
        np.testing.assert_allclose(display.ci95_lower,b-critical*se,atol=1e-8)
        np.testing.assert_allclose(display.ci95_upper,b+critical*se,atol=1e-8)
        # One independently fitted quarter verifies the generalized quarterly implementation.
        quarter=sorted(sample.quarter.unique())[len(sample.quarter.unique())//2]
        sub=sample.loc[sample.quarter.eq(quarter)].copy()
        qparts=[np.ones((len(sub),1)),sub.g_100bp.to_numpy()[:,None]]
        for col in ['company','horizon_month_21d']:
            qparts.append(pd.get_dummies(sub[col],drop_first=True,dtype=float).to_numpy())
        qx=np.column_stack(qparts);qy=sub[direction].to_numpy(float)
        qb=linalg.lstsq(qx,qy,lapack_driver='gelsy')[0];qr=qy-qx@qb;qbread=linalg.inv(qx.T@qx)
        scores=pd.DataFrame(qx*qr[:,None]).groupby(sub.date.to_numpy()).sum().to_numpy()
        qg=sub.date.nunique();qn,qk=qx.shape;qcov=qbread@(scores.T@scores)@qbread*(qg/(qg-1))*((qn-1)/(qn-qk))
        saved_q=pd.read_csv(folder/f'consensus_{direction}_effect_across_quarters_h252.csv').set_index('quarter').loc[quarter]
        assert abs(qb[1]-saved_q.beta)<1e-8
        assert abs(np.sqrt(qcov[1,1])-saved_q.clustered_se)<1e-8
        records.append({'direction':direction,'max_coefficient_difference':beta_error,'max_covariance_difference':cov_error,'all_36_slope_intervals_verified':True,'independent_quarter':quarter})
    return records


def verify(base):
    config=json.loads((base/'config/state_replication.json').read_text())
    meta=json.loads((base/'output/results.json').read_text())
    for p,h in {**meta['input_sha256'],**meta['code_sha256']}.items():
        execution_source(ROOT/p,h)
    state=pd.read_csv(base/'output/state_daily.csv',parse_dates=['date','window_last_fixing_date'])
    windows=independent_window_check(table=state,config=config)
    assert not state.date.duplicated().any()
    if config['indicator']=='fd20':
        from state_replication import construct_state,unique_dates
        panel=pd.read_csv(ROOT/config['fe_panel'],usecols=['date','fixing_day_index','central_parity_usdcny','px_close_1d_log','px_close_1d_log_change'],parse_dates=['date'])
        calendar=unique_dates(panel,['fixing_day_index','central_parity_usdcny','px_close_1d_log','px_close_1d_log_change'])
        sel=json.loads((ROOT/config['daily_selection']).read_text())
        daily=pd.read_csv(ROOT/sel['interpolated']['path'],parse_dates=['fixing_date','information_available_fixing_date'])
        rebuilt=construct_state(calendar=calendar,config=config,daily=daily)
        valid=rebuilt.indicator_log.notna()
        np.testing.assert_allclose(state.indicator_log,rebuilt.indicator_log,atol=1e-12,equal_nan=True)
        actual_info=pd.to_datetime(state.window_information_available_date)
        assert actual_info[valid].eq(rebuilt.window_information_available_date[valid]).all()
        assert actual_info[valid].ge(rebuilt.window_last_fixing_date[valid]).all()
        assert state.loc[valid,'uses_retrospective_information'].eq(rebuilt.loc[valid,'uses_retrospective_information']).all()
    state_counts={}
    for module in meta['modules']:
        sample=pd.read_csv(base/module/'output/sample.csv.gz',parse_dates=['date'])
        assert not sample.duplicated(['date','company','target_id']).any()
        dates=pd.read_csv(base/module/'output/state_dates.csv')
        assert not dates.date.duplicated().any()
        lo,hi=dates.indicator_log.quantile(config['state_quantiles'])
        expected=np.select([sample.indicator_log.le(lo),sample.indicator_log.gt(hi)],['low','high'],default='mid')
        assert sample.state.eq(expected).all()
        merged=sample[['date','indicator_log']].merge(state[['date','indicator_log']],on='date',validate='many_to_one',suffixes=('_sample','_daily'))
        np.testing.assert_allclose(merged.indicator_log_sample,merged.indicator_log_daily,atol=1e-12)
        assert sample.groupby(['horizon_month_21d','state']).size().size==36
        state_counts[module]={'sample_rows':len(sample),'dates':sample.date.nunique(),'states':sample.state.value_counts().to_dict()}
    models=independent_model_checks(base)
    align=consensus_reference(base)
    protection=json.loads((ROOT/config['protection_manifest']).read_text());changes=[]
    for p,h in protection.items():
        try:execution_source(ROOT/p,h)
        except AssertionError:changes.append(p)
    assert not changes,f'Protected pre-existing assets changed: {changes}'
    return {'passed':True,'windows':windows,'samples':state_counts,'independent_models':models,'consensus_independent_covariance':align,
            'protected_preexisting_files':len(protection),'protected_files_unchanged':True,'source_hashes_current':True,
            'protection_interpretation':'Original content identities are preserved, including explicit appendix relocations and before-edit recipe snapshots; current ownership is separate.'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--config',type=Path,required=True)
    args=parser.parse_args();base=args.config.resolve().parents[1]
    result=verify(base)
    json_write(base/'output/independent_validation.json',result)
    print(json.dumps(result,indent=2))
