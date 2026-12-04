"""Independently check all saved interval endpoints and source availability."""
from datetime import datetime,timezone
import json
from pathlib import Path
import numpy as np
import pandas as pd
from audit_quote_alignment import BASE,ROOT,OUT,sha,save_json,refresh_manifest,verify_protection


def main():
    m=json.loads((OUT/'run_metadata.json').read_text());c=m['effective_config']
    paths={name:ROOT/record['path'] for name,record in m['input_identities'].items()}
    for name,p in paths.items():assert sha(p)==m['input_identities'][name]['sha256']
    assert sha(BASE/'code/audit_quote_alignment.py')==m['code_sha256']
    assert sha(Path(__file__))==m['verification_code_sha256']
    assert sha(BASE/'config/quote_alignment.json')==m['config_sha256']
    assert sha(BASE/'docs/specification.md')==m['specification_sha256']
    assert sha(ROOT/m['project_handoff_identity']['path'])==m['project_handoff_identity']['sha256']
    for name,expected in m['output_sha256'].items():assert sha(BASE/name)==expected
    raw=pd.read_excel(paths['received_pillar']);raw.Date=pd.to_datetime(raw.Date);raw=raw.sort_values('Date').set_index('Date')
    cp=pd.read_excel(paths['original_fixing']);cp['日期']=pd.to_datetime(cp['日期']);cp=cp.set_index('日期')['USD/CNY']
    cal=pd.read_csv(paths['canonical_calendar'],usecols=['date','central_parity_usdcny']);cal.date=pd.to_datetime(cal.date)
    assert cal.groupby('date').central_parity_usdcny.nunique().eq(1).all()
    cal=cal.drop_duplicates('date').sort_values('date').set_index('date').central_parity_usdcny
    daily=pd.read_csv(paths['filled_daily']);daily.fixing_date=pd.to_datetime(daily.fixing_date)
    audit=pd.read_csv(OUT/'interval_audit.csv');gaps=pd.read_csv(OUT/'affected_fixing_dates.csv')
    endpoints=pd.read_csv(OUT/'received_endpoint_rows.csv');requests=pd.read_csv(OUT/'missing_quote_requests.csv')
    assert audit.case_id.is_unique and gaps.fixing_date.is_unique
    assert len(audit)==c['expected_mismatched_intervals'] and len(gaps)==2*len(audit)
    assert set(gaps.case_id)==set(audit.case_id)==set(requests.case_id)==set(endpoints.case_id)
    assert not endpoints.duplicated(['case_id','endpoint_role']).any() and not requests.duplicated(['case_id','source_column']).any()
    checked=[]
    for row in audit.itertuples():
        start,missing,end=map(pd.Timestamp,[row.start_predictor_date,row.intervening_fixing_date,row.end_workbook_date])
        assert missing not in raw.index
        assert raw.index[raw.index>start][0]==end
        assert list(cal.index[(cal.index>start)&(cal.index<end)])==[missing]
        a,b=raw.loc[start],raw.loc[end]
        exponent=np.log(a.day_change)/(np.log(a.Xt1730)-np.log(a.Xt830))
        night=np.exp(exponent*(np.log(b.Xt830)-np.log(a.Xt1730)))
        assert abs(night-a.night_change)<c['identity_atol']
        assert abs(a['St+1NT']-a.S_CP*night)<c['identity_atol']
        assert np.isclose(row.received_row_exponent,exponent,rtol=1e-9,atol=1e-10)
        assert np.isclose(row.reconstructed_night_change,night,rtol=0,atol=c['identity_atol'])
        assert row.affected_daily_dates==2 and row.recovered_daily_dates==0
        assert not row.intervening_pillar_row_present and not row.candidate_close_contract_verified and not row.interval_ratio_split_identified
        part=gaps.loc[gaps.case_id.eq(row.case_id)]
        assert set(part.fixing_date)=={missing.date().isoformat(),end.date().isoformat()}
        for gap in part.itertuples():
            date=pd.Timestamp(gap.fixing_date)
            assert np.isclose(cp.loc[date],cal.loc[date],rtol=0,atol=1e-10)
            assert np.isclose(gap.actual_fixing_usdcny,cp.loc[date],rtol=0,atol=1e-10)
            assert not daily.fixing_date.eq(date).any() and not gap.available_in_existing_filled_fd
            assert gap.repair_status=='awaiting_source_quotes'
        for role,date in [('start',start),('end',end)]:
            extract=endpoints.loc[endpoints.case_id.eq(row.case_id)&endpoints.endpoint_role.eq(role)]
            assert len(extract)==1 and pd.Timestamp(extract.Date.iloc[0])==date
            for field in raw.columns:assert np.isclose(extract[field].iloc[0],raw.loc[date,field],rtol=1e-12,atol=1e-10,equal_nan=True)
        quotes=requests.loc[requests.case_id.eq(row.case_id)]
        assert set(quotes.source_column)=={'Xt830','Xt1730','close'} and quotes.date.eq(missing.date().isoformat()).all()
        assert quotes.timezone.eq(c['quote_timezone']).all() and quotes.value.isna().all()
        for q in quotes.itertuples():
            assert q.local_clock==(c['source_morning_clock'] if q.source_column=='Xt830' else c['source_evening_clock'])
        checked.append(dict(case_id=row.case_id,identity_abs_error=float(abs(night-a.night_change)),affected_dates=list(part.fixing_date)))
    # A same-date close quote must not be treated as the received close contract.
    close=pd.read_excel(paths['original_close'],header=4);close.columns=['Date','candidate'];close.Date=pd.to_datetime(close.Date)
    comparison=raw[['close']].reset_index().merge(close,on='Date',validate='one_to_one')
    comparison=comparison.loc[comparison.Date.between(c['sample_start_fixing_date'],c['sample_end_fixing_date'])]
    results=json.loads((OUT/'results.json').read_text())
    assert results['raw_close_comparison_rows']==len(comparison)
    assert results['raw_close_same_date_matches']==int(np.isclose(comparison.close,comparison.candidate,rtol=0,atol=c['close_comparison_atol']).sum())
    assert results['recovered_daily_dates']==0 and results['status']=='awaiting_source_quotes'
    codebook=pd.read_csv(OUT/'codebook.csv')
    for name,table in [('interval_audit',audit),('affected_fixing_dates',gaps),('received_endpoint_rows',endpoints),('missing_quote_requests',requests)]:
        records=codebook.loc[codebook.table.eq(name)]
        assert set(records.field)==set(table.columns) and records.rows.eq(len(table)).all()
        for record in records.itertuples():assert record.missing==table[record.field].isna().sum() and record.unique==table[record.field].nunique()
    protection=verify_protection()
    result=dict(status='passed',checked_at_utc=datetime.now(timezone.utc).isoformat(),code_sha256=sha(Path(__file__)),
        run_metadata_sha256=sha(OUT/'run_metadata.json'),intervals_independently_checked=checked,
        missing_quote_requests_verified=len(requests),protected_scientific_assets_unchanged=protection,
        official_fixings_not_used_as_market_quotes=True,existing_fd_not_modified=True,no_estimation=True,repair_status='awaiting_source_quotes')
    save_json(path=OUT/'independent_validation.json',data=result);refresh_manifest(paths=paths)
    print(json.dumps({'validation':'passed','intervals':len(audit),'affected_daily_dates':len(gaps),'recovered':0,'protected':protection},indent=2))


if __name__=='__main__':main()
