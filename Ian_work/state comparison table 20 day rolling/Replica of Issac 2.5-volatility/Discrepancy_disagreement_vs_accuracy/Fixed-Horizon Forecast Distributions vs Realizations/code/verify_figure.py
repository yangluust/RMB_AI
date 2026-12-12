"""Independently reconstruct saved plotting data; optionally record an actual visual review."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import math
import numpy as np
import pandas as pd

BASE=Path(__file__).resolve().parents[1]
ROOT=BASE.parents[2]
OUT=BASE/'output'
KEY=['date','company','target_id']


def digest(path):
    with path.open('rb') as handle:return hashlib.file_digest(handle,'sha256').hexdigest()


def save(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def quantile(values,p):
    ordered=sorted(values);position=(len(ordered)-1)*p;low=math.floor(position);high=math.ceil(position)
    return ordered[low]+(ordered[high]-ordered[low])*(position-low)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--visual-review-notes');args=parser.parse_args()
    m=json.loads((OUT/'run_metadata.json').read_text());c=m['effective_config']
    for field in ['inputs','code_and_settings_sha256','output_sha256']:
        for name,record in m[field].items():
            path=ROOT/record['path'] if field=='inputs' else BASE/name
            expected=record['sha256'] if field=='inputs' else record
            assert digest(path)==expected,f'Changed {field}: {name}'
    source={k:ROOT/v['path'] for k,v in m['inputs'].items()}
    f=pd.read_csv(source['input_canonical_fact'],usecols=KEY+['target_fixing_date','horizon_fixing_days','forecast_level','forecast_log','risk_set_observed'])
    p=pd.read_csv(source['input_panel'],usecols=['date','central_parity_usdcny','fixing_day_index'])
    calendar=p.drop_duplicates()
    assert calendar.date.is_unique and calendar.fixing_day_index.is_unique
    f=f.loc[f.horizon_fixing_days.eq(c['horizon_fixing_days'])&f.risk_set_observed.eq(True)&np.isfinite(f.forecast_log)].copy()
    f=f.merge(calendar[['date','central_parity_usdcny']].rename(columns={'date':'target_fixing_date','central_parity_usdcny':'realized_fixing_usdcny'}),on='target_fixing_date',how='left',validate='many_to_one')
    f=f.loc[f.realized_fixing_usdcny.notna()].copy()
    f=f.loc[f.groupby('target_id').company.transform('nunique').ge(c['minimum_institutions'])]
    saved=pd.read_csv(OUT/'forecast_observations.csv');summary=pd.read_csv(OUT/'target_summary.csv')
    assert not saved.duplicated(KEY).any() and summary.target_id.is_unique
    compared=[column for column in f.columns if column!='risk_set_observed']
    pd.testing.assert_frame_equal(saved[compared].sort_values(KEY).reset_index(drop=True),f[compared].sort_values(KEY).reset_index(drop=True),check_exact=False,rtol=1e-13,atol=1e-13)
    assert set(saved.target_id)==set(summary.target_id)
    assert saved.horizon_fixing_days.eq(c['horizon_fixing_days']).all() and saved.plot_offset.abs().lt(.4).all()
    assert saved.notna().all().all() and summary.notna().all().all()
    summaries=[]
    for row in summary.itertuples():
        g=saved.loc[saved.target_id.eq(row.target_id)]
        assert g.date.nunique()==1 and g.date.iloc[0]==row.observation_date
        assert g.target_fixing_date.nunique()==1 and g.target_fixing_date.iloc[0]==row.target_fixing_date
        actual=g.realized_fixing_usdcny.iloc[0]
        values=g.forecast_level.tolist();q1,median,q3=[quantile(values,p) for p in c['box_quantiles']]
        bottom=min(v for v in values if v>=q1-c['whisker_iqr_multiplier']*(q3-q1))
        top=max(v for v in values if v<=q3+c['whisker_iqr_multiplier']*(q3-q1))
        expected={'institutions':g.company.nunique(),'distinct_forecasts':len(set(values)),'forecast_min':min(values),'forecast_q25':q1,'forecast_median':median,'forecast_q75':q3,'forecast_max':max(values),'whisker_low':bottom,'whisker_high':top,'realized_fixing_usdcny':actual,'median_minus_realization':median-actual,'share_above_realization':sum(v>actual for v in values)/len(values),'outlier_count':sum(v<bottom or v>top for v in values),'horizon_fixing_days':c['horizon_fixing_days']}
        for field,value in expected.items():assert np.isclose(getattr(row,field),value,rtol=1e-13,atol=1e-12),f'{row.target_id}: {field}'
        # Count actual dated calendar entries independently of the stored horizon index.
        distance=calendar.loc[calendar.date.gt(row.observation_date)&calendar.date.le(row.target_fixing_date)].date.nunique()
        assert distance==c['horizon_fixing_days'],f'Calendar distance mismatch: {row.target_id}'
        summaries.append({'target_id':row.target_id,'institutions':len(values),'fixing_day_distance':distance})
    r=json.loads((OUT/'results.json').read_text())
    assert r['targets']==len(summary) and r['observations']==len(saved)==summary.institutions.sum()
    assert r['distinct_institutions']==saved.company.nunique()
    assert [r['min_institutions'],r['median_institutions'],r['max_institutions']]==[summary.institutions.min(),summary.institutions.median(),summary.institutions.max()]
    assert r['rendering']['plotted_institution_points']==len(saved) and r['rendering']['realization_segments']==len(summary)
    low,high=r['rendering']['shared_y_limits']
    assert low<min(saved.forecast_level.min(),summary.realized_fixing_usdcny.min()) and high>max(saved.forecast_level.max(),summary.realized_fixing_usdcny.max())
    prior=pd.read_csv(source['prior_support_csv']);prior=prior.loc[prior.usable].sort_values('target_id')
    pd.testing.assert_series_equal(summary.institutions.reset_index(drop=True),prior.institutions.reset_index(drop=True))
    assert summary.target_id.tolist()==prior.target_id.tolist()
    book=pd.read_csv(OUT/'codebook.csv')
    for name,table in [('forecast_observations',saved),('target_summary',summary)]:
        records=book.loc[book.table.eq(name)]
        assert set(records.field)==set(table.columns)
        for row in records.itertuples():
            s=table[row.field]
            assert row.rows==len(table) and row.missing==s.isna().sum() and row.unique==s.nunique()
            if pd.api.types.is_numeric_dtype(s):
                for field,expected in [('mean',s.mean()),('std',s.std()),('min',s.min()),('max',s.max())]:assert np.isclose(getattr(row,field),expected,rtol=1e-12,atol=1e-12)
    protection=json.loads((OUT/'audit/protection_before.json').read_text())['protected_assets']
    for name,expected in protection.items():assert digest(ROOT/name)==expected,f'Parent changed: {name}'
    now=datetime.now(timezone.utc).isoformat()
    record={'status':'passed','checked_at_utc':now,'metadata_sha256':digest(OUT/'run_metadata.json'),'verifier_sha256':digest(Path(__file__)),'canonical_source_keys_and_forecast_values_match':True,'quantiles_and_whiskers_independently_recomputed':True,'dated_fixing_calendar_distance_checked':True,'codebook_actual_data_profile_checked':True,'all_institution_points_and_outliers_retained':True,'source_config_code_output_hashes_checked':True,'previous_support_counts_match':True,'protected_parent_assets_unchanged':len(protection),'targets':summaries}
    save(OUT/'independent_validation.json',record)
    if args.visual_review_notes:
        visual={'status':'passed','checked_at_utc':now,'notes':args.visual_review_notes,'scope':['fresh full-resolution PNG','rendered vector PDF'],'reviewed_output_sha256':{r['png']:digest(BASE/r['png']),r['pdf']:digest(BASE/r['pdf'])},'numeric_validation_sha256':digest(OUT/'independent_validation.json')}
        save(OUT/'visual_review.json',visual)
    records=[{'path':str(p.relative_to(BASE)),'sha256':digest(p)} for p in sorted(BASE.rglob('*')) if p.is_file() and p.name!='SOURCE_MANIFEST.csv' and '__pycache__' not in p.parts]
    pd.DataFrame(records).to_csv(BASE/'SOURCE_MANIFEST.csv',index=False)
    print(json.dumps({'status':'passed','targets':len(summary),'institution_forecasts':len(saved),'protected_parent_assets':len(protection),'visual_review':json.loads((OUT/'visual_review.json').read_text())['status']},indent=2))


if __name__=='__main__':main()
