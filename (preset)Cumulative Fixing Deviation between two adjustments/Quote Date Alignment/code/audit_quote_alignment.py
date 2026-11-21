"""Build an evidence audit and missing-quote requests; see ../docs/specification.md."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import hashlib,json,os,platform,sys
from pathlib import Path
import numpy as np
import pandas as pd
import openpyxl

BASE=Path(__file__).resolve().parents[1]
ROOT=BASE.parents[1]
OUT=BASE/'output'
HANDOFF=ROOT/'docs/fd_quote_alignment_handoff.md'


def sha(path:Path)->str:
    with path.open('rb') as handle:return hashlib.file_digest(handle,'sha256').hexdigest()


def save_json(*,path:Path,data:dict)->None:
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')


def load_inputs(*,config:dict)->tuple[dict,dict]:
    paths={name:ROOT/rel for name,rel in config['inputs'].items()}
    hashes={name:sha(path) for name,path in paths.items()}
    meta=json.loads(paths['filled_metadata'].read_text())
    assert hashes['filled_daily']==meta['output_hashes']['daily_residuals.csv']
    assert hashes['transition_status']==meta['output_hashes']['transition_status.csv']
    for name,suffix in [('received_pillar','/input/new_pillar1724.xlsx'),('canonical_calendar','/input/daily_fixing_event_panel_exposure_20bp.csv.gz')]:
        matches=[v for k,v in meta['input_hashes'].items() if k.endswith(suffix)]
        assert len(matches)==1 and hashes[name]==matches[0],f'Canonical input identity changed: {name}'
    return paths,hashes


def read_tables(*,paths:dict)->dict:
    pillar=pd.read_excel(paths['received_pillar']);pillar.Date=pd.to_datetime(pillar.Date)
    fixing=pd.read_excel(paths['original_fixing']);fixing['日期']=pd.to_datetime(fixing['日期'])
    close=pd.read_excel(paths['original_close'],header=4)
    assert list(close.columns)==['Dates','PX_CLOSE_1D']
    close=close.rename(columns={'Dates':'date','PX_CLOSE_1D':'candidate_px_close_1d'});close.date=pd.to_datetime(close.date,errors='raise')
    calendar=pd.read_csv(paths['canonical_calendar'],usecols=['date','central_parity_usdcny']);calendar.date=pd.to_datetime(calendar.date)
    assert calendar.groupby('date').central_parity_usdcny.nunique().eq(1).all()
    calendar=calendar.drop_duplicates('date').sort_values('date').reset_index(drop=True)
    daily=pd.read_csv(paths['filled_daily']);daily.fixing_date=pd.to_datetime(daily.fixing_date)
    status=pd.read_csv(paths['transition_status'])
    for field in ['predictor_date','next_fixing_date','workbook_next_date']:status[field]=pd.to_datetime(status[field])
    assert pillar.Date.is_unique and fixing['日期'].is_unique and calendar.date.is_unique and daily.fixing_date.is_unique and status.predictor_date.is_unique and close.date.is_unique
    return dict(pillar=pillar.sort_values('Date').reset_index(drop=True),fixing=fixing,close=close,calendar=calendar,daily=daily,status=status)


def make_audit(*,tables:dict,config:dict)->tuple[dict,dict]:
    raw=tables['pillar'];cp=tables['fixing'].set_index('日期')['USD/CNY'];cal=tables['calendar'].set_index('date').central_parity_usdcny
    close=tables['close'].set_index('date').candidate_px_close_1d
    select=tables['status'].loc[tables['status'].date_alignment_status.eq('date_mismatch') & tables['status'].next_fixing_date.between(config['sample_start_fixing_date'],config['sample_end_fixing_date'])]
    select=select.sort_values('predictor_date')
    assert len(select)==config['expected_mismatched_intervals']
    intervals=[];affected=[];endpoints=[];requests=[]
    for number,item in enumerate(select.itertuples(),1):
        case=f'interval_{number:02d}';start=item.predictor_date;missing=item.next_fixing_date;end=item.workbook_next_date
        ix=raw.index[raw.Date.eq(start)][0];a=raw.iloc[ix];b=raw.iloc[ix+1]
        assert b.Date==end and not raw.Date.eq(missing).any()
        interior=cal.loc[(cal.index>start)&(cal.index<end)]
        assert list(interior.index)==[missing],f'Unexpected intervening fixing set: {case}'
        assert missing<end
        for date in [start,missing,end]:
            assert date in cp.index and np.isfinite(cp.loc[date]) and np.isclose(cp.loc[date],cal.loc[date],rtol=0,atol=1e-10)
        assert np.isclose(a.S_CP,cp.loc[start],rtol=0,atol=1e-10) and np.isclose(b.S_CP,cp.loc[end],rtol=0,atol=1e-10)
        k=np.log(a.day_change)/np.log(a.Xt1730/a.Xt830)
        predicted=(b.Xt830/a.Xt1730)**k
        assert np.isfinite(k) and abs(predicted-a.night_change)<config['identity_atol']
        assert abs(a['St+1NT']-a.S_CP*a.night_change)<config['identity_atol']
        for date in [missing,end]:assert not tables['daily'].fixing_date.eq(date).any()
        intervals.append(dict(case_id=case,start_predictor_date=start.date().isoformat(),intervening_fixing_date=missing.date().isoformat(),end_workbook_date=end.date().isoformat(),
            affected_daily_dates=2,intervening_fixing_usdcny=float(cp.loc[missing]),end_fixing_usdcny=float(cp.loc[end]),
            start_x_evening=float(a.Xt1730),end_x_morning=float(b.Xt830),received_night_change=float(a.night_change),
            received_row_exponent=float(k),reconstructed_night_change=float(predicted),night_identity_abs_error=float(abs(predicted-a.night_change)),
            intervening_pillar_row_present=False,raw_close_candidate_present=missing in close.index,
            raw_close_candidate_usdcny=float(close.loc[missing]) if missing in close.index else None,
            candidate_close_contract_verified=False,interval_ratio_split_identified=False,recovered_daily_dates=0,status='awaiting_source_quotes'))
        for date,reason in [(missing,'missing_intermediate_pillar'),(end,'missing_preceding_predictor_row')]:
            affected.append(dict(case_id=case,fixing_date=date.date().isoformat(),actual_fixing_usdcny=float(cp.loc[date]),
                available_in_existing_filled_fd=False,missing_reason=reason,repair_status='awaiting_source_quotes'))
        for role,row in [('start',a),('end',b)]:
            extract=row.to_dict();extract['Date']=row.Date.date().isoformat()
            endpoints.append(dict(case_id=case,endpoint_role=role,**extract))
        for field,clock,unit,purpose in [('Xt830',config['source_morning_clock'],'received rescaled basket-index units','First missing daily night component'),
            ('Xt1730',config['source_evening_clock'],'received rescaled basket-index units','Intervening day and next daily night components'),
            ('close',config['source_evening_clock'],'RMB per USD','Intervening predictor close under memo quotation contract')]:
            requests.append(dict(quote_request_id=f'{case}_{field}',case_id=case,date=missing.date().isoformat(),source_column=field,local_clock=clock,
                timezone=config['quote_timezone'],unit=unit,purpose=purpose,value=np.nan,source_path=None,source_sha256=None,native_quote_timestamp=None,
                basket_weights_vintage=None,basket_rescaling_contract=None,verification_status='not_supplied'))
    audit=pd.DataFrame(intervals);gaps=pd.DataFrame(affected)
    assert audit.case_id.is_unique and gaps.fixing_date.is_unique and len(gaps)==2*len(audit)
    merged=raw[['Date','close']].merge(tables['close'],left_on='Date',right_on='date',validate='one_to_one')
    merged=merged.loc[merged.Date.between(config['sample_start_fixing_date'],config['sample_end_fixing_date'])]
    comparisons=len(merged);matches=int((abs(merged.close-merged.candidate_px_close_1d)<=config['close_comparison_atol']).sum())
    expected=set(cal.loc[config['sample_start_fixing_date']:config['sample_end_fixing_date']].index)
    absent=expected-set(tables['daily'].fixing_date)
    assert set(pd.to_datetime(gaps.fixing_date)).issubset(absent)
    results=dict(spec_id=config['spec_id'],status='awaiting_source_quotes',intervals=len(audit),affected_daily_dates=len(gaps),
        recovered_daily_dates=0,missing_quote_scalars=len(requests),existing_filled_daily_rows=len(tables['daily']),
        current_expected_fixing_days=len(expected),current_missing_fixing_days=len(absent),
        raw_close_comparison_rows=comparisons,raw_close_same_date_matches=matches,
        user_source_availability=config['user_source_availability'],interval_details=audit.to_dict('records'))
    return dict(interval_audit=audit,affected_fixing_dates=gaps,received_endpoint_rows=pd.DataFrame(endpoints),missing_quote_requests=pd.DataFrame(requests)),results


def search_source_names()->dict:
    roots=[Path('/Users/ianwang/Desktop'),Path('/Users/ianwang/Downloads')]
    excluded={str(ROOT),'/Users/ianwang/Desktop/lumpy forecast in CNY:USD legacy','/Users/ianwang/Desktop/lumpy forecast in CNY:USD availability audit'}
    found=[]
    for root in roots:
        for current,dirs,names in os.walk(root):
            dirs[:]=[d for d in dirs if str(Path(current)/d) not in excluded and d not in ['node_modules','.git','.venv','__pycache__','.cache','Library']]
            for name in names:
                path=Path(current)/name
                if any(key in name.lower() for key in ['cfets','830','1730','pillar','basket','cpr']) and path.suffix.lower() in ['.xlsx','.xls','.csv','.zip','.rar','.7z','.gz']:found.append(str(path))
    return dict(roots=list(map(str,roots)),excluded=list(sorted(excluded)),method='Filename search only; legacy contents not read',candidate_paths=sorted(found))


def build_codebook(*,tables:dict)->pd.DataFrame:
    rows=[]
    definitions={'case_id':'Unique interval identifier','fixing_date':'Actual Chinese fixing date','intervening_fixing_date':'Chinese fixing day absent from the received pillar table',
        'start_predictor_date':'Last received predictor date before the omitted day','end_workbook_date':'Received endpoint of the original night ratio',
        'received_row_exponent':'Exponent inferred from the received day ratio; not an independently verified basket weight',
        'night_identity_abs_error':'Absolute difference between the received night ratio and reconstruction from its actual endpoints',
        'candidate_close_contract_verified':'Whether the original close has been verified as the memo Tokyo 17:30 quote; currently false',
        'interval_ratio_split_identified':'Whether sufficient quotes are present to identify both daily components; currently false',
        'quote_request_id':'Unique missing scalar quote request','source_column':'Required received-workbook field','value':'Required market quote or compatible basket index; intentionally missing',
        'local_clock':'Required quote clock under the memo','timezone':'IANA quote timezone','Date':'Received endpoint date',
        'Xt830':'Received rescaled morning basket index','Xt1730':'Received rescaled evening basket index','S_CP':'Received official USD/CNY fixing',
        'close':'Received Tokyo 17:30 spot close','day_change':'Received day basket ratio','night_change':'Received interval night basket ratio',
        'StDT':'Received day pillar equal to fixing times day ratio','St+1NT':'Received night pillar equal to fixing times interval night ratio',
        'Sbart+1':'Received combined pillar equal to day pillar times night pillar divided by fixing'}
    for table_name,table in tables.items():
        for field in table.columns:
            s=table[field]
            unit='identifier/text'
            if 'usdcny' in field or field in ['S_CP','close','StDT','St+1NT','Sbart+1']:unit='RMB per USD'
            elif 'x_evening' in field or 'x_morning' in field or field in ['Xt830','Xt1730']:unit='received rescaled basket-index units'
            elif 'change' in field or 'error' in field or field=='received_row_exponent':unit='dimensionless'
            elif 'dates' in field and pd.api.types.is_numeric_dtype(s):unit='fixing-day count'
            elif pd.api.types.is_bool_dtype(s):unit='boolean'
            elif 'date' in field.lower():unit='calendar date'
            elif field=='value':unit='see unit in corresponding request row'
            numeric=pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s)
            rows.append(dict(table=table_name,field=field,definition=definitions.get(field,field.replace('_',' ').capitalize()),unit=unit,
                dtype=str(s.dtype),rows=len(s),missing=int(s.isna().sum()),unique=int(s.nunique()),
                min=float(s.min()) if numeric and s.notna().any() else None,max=float(s.max()) if numeric and s.notna().any() else None))
    return pd.DataFrame(rows)


def write_report(*,results:dict)->None:
    r=results
    lines=['# Quote date alignment: nine intervals','',
        f"All {r['intervals']} intervals have been audited. They affect {r['affected_daily_dates']} daily FD dates. Restored daily FD values: **{r['recovered_daily_dates']}**. Status: **awaiting original market quotes**.",'',
        'China published an official fixing on every omitted day. The received table drops a whole pillar row for that day; its preceding night factor spans to the following workbook date. Therefore, the missingness is not solely an incorrect date label.','',
        '| Last received predictor | Missing pillar day | Next received day | Affected daily FD dates |',
        '|---|---|---|---:|']
    for row in r['interval_details']:lines.append(f"| {row['start_predictor_date']} | {row['intervening_fixing_date']} | {row['end_workbook_date']} | {row['affected_daily_dates']} |")
    lines.extend(['','## What was checked','',
        '- Actual fixings on both affected dates match the original fixing workbook and the existing fixing calendar.',
        '- All nine saved night ratios match their full received endpoints, with the exponent inferred from the corresponding received day ratio.',
        '- Both affected dates in every interval are absent from the current filled daily FD series.',
        f"- The PX_CLOSE_1D file matches the received same-date close on only {r['raw_close_same_date_matches']} of {r['raw_close_comparison_rows']} compared rows. It is not accepted as the required Tokyo 17:30 quote.",
        '- The user confirmed that the original CFETS and 830/1730 files are not currently available. The bounded source-file search and its exclusions are recorded in output/source_search.json.','',
        '## Exact data request','',
        f"For each missing pillar day, obtain the compatible morning basket index, evening basket index and Tokyo 17:30 USD/CNY market quote. The {r['missing_quote_scalars']} scalar requirements are listed in [missing_quote_requests.csv](output/missing_quote_requests.csv). Basket-index values need the source weights and rescaling convention, or raw currency quotes that allow those indices to be reconstructed. Official fixing cross rates cannot replace market quotes.",'',
        'No existing input, model, daily/cumulative FD or regression has been changed. No new FD series or fitted residual is presented as recovered. The whole-interval ratio cannot be divided into two daily ratios without the missing quote endpoints.','',
        'The initial R1 training shortage and the separate 2020-12-31 source gap are outside this task. Existing public-holiday transitions that already match the fixing calendar are unaffected.','',
        '## Rebuild and validation','',
        'Use the existing bundled Python runtime recorded in output/run_metadata.json:','',
        '```bash','python code/audit_quote_alignment.py --config config/quote_alignment.json','python code/verify_quote_alignment.py','```','',
        'Definitions and restoration conditions are in docs/specification.md. The four audit tables, actual-data codebook, execution identities and numerical checks are in output/. SOURCE_MANIFEST.csv inventories this isolated module. The parent model is not rerun.'])
    (BASE/'README.md').write_text('\n'.join(lines)+'\n')
    handoff=['# FD quote date alignment handoff','',
        'Updated 2026-10-08. The user authorized investigation and evidence-supported repair of the quote-date alignment gaps.','',
        f"Audited {r['intervals']} mismatched intervals affecting {r['affected_daily_dates']} daily fixing dates. Recovered daily FD values: {r['recovered_daily_dates']}. Status: awaiting original market quotes.",'',
        'Each interval has an intervening Chinese fixing whose complete pillar row is absent from the received workbook. The saved night ratio spans to the next workbook endpoint, and its identity was checked using the received basket indices. A full-interval ratio does not identify the two daily components.','',
        f"The existing PX_CLOSE_1D table matches the received same-date close on {r['raw_close_same_date_matches']} of {r['raw_close_comparison_rows']} compared rows. Its time/field contract has not been verified as the memo Tokyo 17:30 close; it was not inserted as a replacement.",'',
        f"The user confirmed the upstream CFETS and 830/1730 source files are not currently available. Missing requirements: {r['missing_quote_scalars']} scalar quotes/compatible indices across the omitted dates. Values remain unknown.",'',
        'Authority: `(preset)Cumulative Fixing Deviation between two adjustments/Quote Date Alignment/output/results.json`, interval_audit.csv, affected_fixing_dates.csv and missing_quote_requests.csv. README.md and this handoff are generated from those results. Definitions are in that module docs/specification.md.','',
        'Run code/audit_quote_alignment.py, then code/verify_quote_alignment.py using the recorded bundled runtime. The isolated module owns its manifest, input/code identities, actual-data codebook and independent validation. The existing model code, original inputs, both daily/cumulative FD versions and regressions are preserved; no estimator was run.','',
        'Next dependent step: obtain compatible morning/evening basket quotes and the evening USD/CNY quote for the listed omitted days. Record timestamps, source/vintage and basket scaling, validate the two reconstructed daily transitions, and estimate an isolated FD variant using the shared estimator. Do not relabel the received long-interval factor as a single-day value, duplicate its change, or fill unknown quotes with zeros.','',
        'The separate 2020-12-31 missing pillar and initial R1 training shortage are outside this authorization. Other completed work, including the two FD-version regressions and presentation outputs, retains its prior identities. The meeting interpretation is now supported by a completed nine-interval source audit; numerical recovery is still pending.']
    HANDOFF.write_text('\n'.join(handoff)+'\n')


def refresh_manifest(*,paths:dict)->None:
    rows=[]
    for p in sorted(BASE.rglob('*')):
        if not p.is_file() or p==BASE/'SOURCE_MANIFEST.csv' or '__pycache__' in p.parts or p.name=='.DS_Store':continue
        rows.append(dict(path=str(p.relative_to(BASE)),role='audit_module',sha256=sha(p),size_bytes=p.stat().st_size))
    for name,p in paths.items():rows.append(dict(path=os.path.relpath(p,BASE),role=f'protected_input:{name}',sha256=sha(p),size_bytes=p.stat().st_size))
    rows.append(dict(path=os.path.relpath(HANDOFF,BASE),role='generated_project_handoff',sha256=sha(HANDOFF),size_bytes=HANDOFF.stat().st_size))
    pd.DataFrame(rows).to_csv(BASE/'SOURCE_MANIFEST.csv',index=False)


def verify_protection()->int:
    protected=json.loads((OUT/'audit/protection_before.json').read_text())['protected_files']
    for name,expected in protected.items():assert sha(ROOT/name)==expected,f'Protected scientific asset changed: {name}'
    return len(protected)


def main()->None:
    parser=argparse.ArgumentParser();parser.add_argument('--config',type=Path,default=BASE/'config/quote_alignment.json');args=parser.parse_args()
    config_path=args.config.resolve();config=json.loads(config_path.read_text())
    paths,hashes=load_inputs(config=config);tables=read_tables(paths=paths);outputs,results=make_audit(tables=tables,config=config)
    for name,table in outputs.items():table.to_csv(OUT/f'{name}.csv',index=False)
    build_codebook(tables=outputs).to_csv(OUT/'codebook.csv',index=False)
    save_json(path=OUT/'source_search.json',data=search_source_names());save_json(path=OUT/'results.json',data=results)
    write_report(results=json.loads((OUT/'results.json').read_text()))
    assert all(sha(path)==hashes[name] for name,path in paths.items())
    protected=verify_protection()
    validation=dict(status='passed',checked_at_utc=datetime.now(timezone.utc).isoformat(),nine_intervals_checked=len(outputs['interval_audit']),
        actual_fixing_dates_verified=len(outputs['affected_fixing_dates']),received_full_interval_identities_valid=True,
        all_eighteen_dates_absent_from_existing_daily=True,missing_quotes_not_imputed=True,no_estimators_executed=True,
        scientific_assets_unchanged=protected,repair_status='awaiting_source_quotes')
    save_json(path=OUT/'validation.json',data=validation)
    output_paths=[*OUT.glob('*.csv'),OUT/'results.json',OUT/'source_search.json',OUT/'validation.json',BASE/'README.md']
    metadata=dict(generated_at_utc=datetime.now(timezone.utc).isoformat(),actual_command=sys.argv,effective_config=config,
        input_identities={name:dict(path=str(path.relative_to(ROOT)),sha256=hashes[name]) for name,path in paths.items()},
        code_sha256=sha(Path(__file__)),verification_code_sha256=sha(BASE/'code/verify_quote_alignment.py'),config_sha256=sha(config_path),
        specification_sha256=sha(BASE/'docs/specification.md'),output_sha256={str(p.relative_to(BASE)):sha(p) for p in output_paths},
        project_handoff_identity=dict(path=str(HANDOFF.relative_to(ROOT)),sha256=sha(HANDOFF)),
        runtime=dict(python=sys.version,executable=sys.executable,platform=platform.platform(),pandas=pd.__version__,numpy=np.__version__,openpyxl=openpyxl.__version__),
        environment_lock=None,git_checkout=(ROOT/'.git').exists(),estimation='none',data_recovery='none; required quotes unavailable')
    save_json(path=OUT/'run_metadata.json',data=metadata);refresh_manifest(paths=paths)
    print(json.dumps({k:results[k] for k in ['status','intervals','affected_daily_dates','recovered_daily_dates','missing_quote_scalars']},indent=2))


if __name__=='__main__':main()
