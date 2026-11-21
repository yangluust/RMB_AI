"""Independently verify the single-primary FD pipeline by direct interval sums."""
from pathlib import Path
import argparse
import json
import sys
import numpy as np
import pandas as pd

BASE=Path(__file__).resolve().parents[1]
PROJECT=BASE.parent
sys.path.insert(0,str(BASE/'code'))
from build_primary_fd import sha,save_json,daily_calendar,DEFAULT_CONFIG,KEY


def verify(config_path=DEFAULT_CONFIG):
    config=json.loads(config_path.read_text());out=BASE/'Cumulative FD Variants/output'
    paths={k:PROJECT/v['path'] for k,v in config['inputs'].items()}
    primary=PROJECT/config['primary_daily_path'];assert sha(primary)==config['primary_daily_sha256']
    for k,p in paths.items():assert sha(p)==config['inputs'][k]['sha256']
    daily=pd.read_csv(primary,float_precision='round_trip');source=pd.read_csv(paths['canonical_panel'],float_precision='round_trip',low_memory=False)
    base_cfg=json.loads(paths['base_config'].read_text());source=source.loc[source.horizon_fixing_days.le(base_cfg['max_horizon_fixing_days'])].copy()
    if 'revision_event' not in source:source['revision_event']=source.numerical_revision_today.fillna(0).astype(bool).astype('int8')
    cal=daily_calendar(daily=daily,panel=source,max_horizon=base_cfg['max_horizon_fixing_days'])
    values=cal.daily_fd_log.to_numpy(float);first=int(np.flatnonzero(np.isfinite(values))[0]);warm=cal.is_in_sample_warmup.to_numpy(bool);interp=cal.is_interpolated.to_numpy(bool);short=cal.is_short_segment_fill.to_numpy(bool)
    information=pd.to_datetime(cal.information_available_fixing_date).to_numpy(dtype='datetime64[ns]')
    ledger=pd.read_csv(out/'interval_ledger.csv.gz',float_precision='round_trip')
    assert ledger.interval_id.is_unique
    reference=[]
    for row in ledger.itertuples():
        current=int(row.fixing_day_index);reset=row.previous_forecast_reset_fixing_day_index
        if pd.isna(reset):reference.append((row.interval_id,np.nan,np.nan,np.nan,np.nan,np.nan,None,0,0,0));continue
        reset=int(reset);assert 0<=reset<current
        block=values[reset+1:current];n=current-reset-1;observed=int(np.isfinite(block).sum());complete=(current>=first and observed==n)
        net=float(block.sum()) if complete else np.nan;absolute=float(np.abs(block).sum()) if complete else np.nan
        available_info=information[reset+1:current];available_info=available_info[~np.isnat(available_info)]
        info=(np.datetime_as_string(available_info.max(),unit='D') if len(available_info) else str(cal.fixing_date.iloc[current-1])) if complete else None
        reference.append((row.interval_id,net,absolute,n,observed,n-observed,info,int(warm[reset+1:current].sum()),int(interp[reset+1:current].sum()),int(short[reset+1:current].sum())))
    expected=pd.DataFrame(reference,columns=['interval_id','net','daily_absolute','expected_days','observed_days','missing_days','information_date','warmup_days','interpolated_days','short_days']).set_index('interval_id')
    indexed=ledger.set_index('interval_id');expected=expected.reindex(indexed.index)
    for actual,reference in [('interval_expected_days','expected_days'),('interval_observed_days','observed_days'),('interval_missing_days','missing_days')]:
        np.testing.assert_allclose(indexed[actual],expected[reference],atol=0,equal_nan=True)
    has_reset=indexed.previous_forecast_reset_fixing_day_index.notna()
    for actual,reference in [('interval_in_sample_warmup_days','warmup_days'),('interval_interpolated_days','interpolated_days'),('interval_short_segment_filled_days','short_days')]:
        np.testing.assert_allclose(indexed.loc[has_reset,actual],expected.loc[has_reset,reference],atol=0)
    actual_info=indexed.interval_information_available_fixing_date.fillna('')
    assert actual_info.eq(expected.information_date.fillna('')).all()
    results={};panels={}
    for measure in config['variants']:
        path=out/measure/'cumulative_fd_panel.csv.gz';table=pd.read_csv(path,float_precision='round_trip',low_memory=False)
        assert len(table)==len(source) and not table.duplicated(KEY).any()
        for c in KEY+['fixing_day_index','previous_forecast_reset_fixing_day_index','horizon_fixing_days','revision_event']:
            pd.testing.assert_series_equal(table[c].reset_index(drop=True),source[c].reset_index(drop=True),check_names=False,check_dtype=False)
        assert table.interval_id.isin(indexed.index).all()
        accumulation='net' if measure=='net' else 'daily_absolute'
        reference=table.interval_id.map(expected[accumulation])
        np.testing.assert_allclose(table.cumulative_fd_log,reference,atol=1e-12,equal_nan=True)
        np.testing.assert_allclose(table.cumulative_fd_bp,reference*config['bp_per_log_unit'],atol=1e-8,equal_nan=True)
        assert table.interval_is_complete.eq(reference.notna().astype(int)).all()
        if measure=='daily_absolute_intensity':
            mask=reference.notna()&table.interval_expected_days.gt(0)
            expected_intensity=reference.where(mask)/table.interval_expected_days.where(mask)
            np.testing.assert_allclose(table.cumulative_fd_intensity_log_per_fixing_day,expected_intensity,atol=1e-12,equal_nan=True)
            np.testing.assert_allclose(table.cumulative_fd_intensity_bp_per_fixing_day,expected_intensity*config['bp_per_log_unit'],atol=1e-8,equal_nan=True)
            assert table.loc[~mask,'cumulative_fd_intensity_bp_per_fixing_day'].isna().all()
            assert table.intensity_is_defined.eq(mask).all()
        panels[measure]=table
        results[measure]={'rows':len(table),'available':int(table[config['variants'][measure]['value_column']].notna().sum())}
    complete=panels['net'].cumulative_fd_log.notna()
    assert (panels['daily_absolute'].loc[complete,'cumulative_fd_log']+1e-12>=panels['net'].loc[complete,'cumulative_fd_log'].abs()).all()
    comparisons={}
    for measure,identity in config['comparison_inputs'].items():
        path=PROJECT/identity['path']
        if not path.is_file():
            comparisons[measure]={'skipped':True,'reason':'retired interpolated panel is not shipped in the code-only snapshot'}
            continue
        assert sha(path)==identity['sha256']
        prior=pd.read_csv(path,float_precision='round_trip',low_memory=False);current=panels[measure]
        assert len(prior)==len(current)
        pd.testing.assert_frame_equal(prior[KEY],current[KEY],check_dtype=False)
        col='cumulative_fd_intensity_bp_per_fixing_day' if measure=='daily_absolute_intensity' else 'cumulative_fd_bp'
        np.testing.assert_allclose(current[col],prior[col],atol=1e-8,equal_nan=True)
        comparisons[measure]={'archived_current_interpolated_values_preserved':True,'comparison_sha256':sha(path)}
    registry=json.loads((BASE/'config/daily_fd_version_selection.json').read_text())
    assert len(registry['active_primary_versions'])==1
    assert registry['primary']['path']==config['primary_daily_path']
    assert sha(PROJECT/registry['primary']['path'])==registry['primary']['sha256']
    assert set(p.parent.name for p in out.glob('*/cumulative_fd_panel.csv.gz'))==set(config['variants'])
    record={'passed':True,'daily_primary_bytes_preserved':True,'daily_available_dates':int(daily.daily_fd_log.notna().sum()),'short_segment_dates':int(daily.is_short_segment_fill.sum()),'interpolated_dates':int(daily.is_interpolated.sum()),'remaining_gaps':int(daily.daily_fd_log.isna().sum()),'intervals_directly_summed':len(ledger),'panel_keys_and_source_rows_match':True,'interval_provenance_and_information_dates_verified':True,'no_partial_interval_division':True,'zero_length_intensity_missing':True,'missing_cumulative_intensity_missing':True,'only_three_active_cumulative_exports':True,'sole_primary_registry':True,'variants':results,'archived_value_comparisons':comparisons,'verification_code_sha256':sha(Path(__file__))}
    return record


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--config',type=Path,default=DEFAULT_CONFIG);args=parser.parse_args()
    result=verify(args.config.resolve());out=BASE/'Cumulative FD Variants/output'
    save_json(out/'independent_validation.json',result)
    for name in ['results.json','run_metadata.json']:
        path=out/name;data=json.loads(path.read_text());data['independent_validation']='passed';save_json(path,data)
    print(json.dumps(result,ensure_ascii=False,indent=2))
