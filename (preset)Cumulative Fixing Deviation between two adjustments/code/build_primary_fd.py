"""Build only the adopted primary FD and its three cumulative views; no estimation.

Definition and migration ownership: ../docs/primary_fd_specification.md.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import platform
import sys
import numpy as np
import pandas as pd

PRESET=Path(__file__).resolve().parents[1]
PROJECT=PRESET.parent
DEFAULT_CONFIG=PRESET/'config/primary_fd.json'
KEY=['date','company','target_id']


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save_json(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,default=str,allow_nan=False)+'\n')


def load_module(path,name):
    spec=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod


def save_table(table,path):
    path.parent.mkdir(parents=True,exist_ok=True)
    compression={'method':'gzip','mtime':0} if path.name.endswith('.gz') else None
    table.to_csv(path,index=False,compression=compression,date_format='%Y-%m-%d')


def intensity_values(*,cumulative,expected_days,complete):
    defined=cumulative.notna()&expected_days.gt(0)&complete.eq(1)
    return cumulative.where(defined)/expected_days.where(defined)


def daily_calendar(*,daily,panel,max_horizon):
    source=panel.loc[panel.horizon_fixing_days.le(max_horizon)]
    calendar=source[['date','fixing_day_index','central_parity_usdcny']].drop_duplicates().sort_values('fixing_day_index').rename(columns={'date':'fixing_date','central_parity_usdcny':'actual_fixing_usdcny'})
    assert calendar.fixing_date.is_unique and calendar.fixing_day_index.is_unique
    assert np.array_equal(calendar.fixing_day_index,np.arange(len(calendar)))
    result=calendar.merge(daily.drop(columns=['actual_fixing_usdcny']),on='fixing_date',how='left',validate='one_to_one')
    assert set(daily.fixing_date).issubset(set(calendar.fixing_date))
    result['is_within_daily_source_coverage']=result.fixing_date.isin(daily.fixing_date)
    result['is_in_sample_warmup']=result.fd_origin.isin(['in_sample_warmup','in_sample_short_segment'])
    for col in ['is_interpolated','is_short_segment_fill']:result[col]=result[col].fillna(False).astype(bool)
    result['fd_origin']=result.fd_origin.fillna('unavailable')
    return result.reset_index(drop=True)


def codebook(tables,definitions):
    extra={
        'cumulative_fd_intensity_log_per_fixing_day':('Daily-absolute cumulative log FD / interval_expected_days; undefined for missing cumulative FD, incomplete intervals, or nonpositive length.','log units per fixing day'),
        'cumulative_fd_intensity_bp_per_fixing_day':('Daily-absolute cumulative bp FD / interval_expected_days; never uses observed/partial days.','bp per fixing day'),
        'intensity_is_defined':('Complete, available daily-absolute cumulative FD and strictly positive expected interval length.','boolean'),
        'intensity_status':('defined, zero_length_interval, missing_cumulative_fd or missing_interval_length.','category'),
        'fd_measure':('Selected adopted measure: net, daily_absolute or daily_absolute_intensity.','category'),
        'predicted_fixing_usdcny':('Upstream model-implied or interpolated fixing level; copied unchanged from the adopted daily file.','RMB per USD'),
        'information_available_fixing_date':('Latest input information date needed for this daily residual, including future interpolation anchors and in-sample fitting.','date'),
        'daily_fd_log':('Actual log fixing minus model-implied log fixing; selected interpolated and short-segment-filled primary.','log units'),
        'daily_fd_bp':('daily_fd_log multiplied by 10,000.','log bp'),
    }
    definitions={**definitions,**extra};rows=[]
    for name,table in tables.items():
        for field,v in table.items():
            definition,unit=definitions.get(field,('Unchanged upstream provenance field; see the archived short-segment/interpolation specification.','inherited'))
            row={'table':name,'field':field,'definition':definition,'unit':unit,'dtype':str(v.dtype),'rows':len(v),'missing':int(v.isna().sum()),'unique':int(v.nunique())}
            if pd.api.types.is_numeric_dtype(v) and not pd.api.types.is_bool_dtype(v):
                for name_stat,func in [('min','min'),('max','max'),('mean','mean'),('std','std')]:
                    value=getattr(v,func)();row[name_stat]=float(value) if pd.notna(value) else None
            rows.append(row)
    return pd.DataFrame(rows)


def build(config_path=DEFAULT_CONFIG):
    config=json.loads(config_path.read_text());out=PRESET/'Cumulative FD Variants/output';out.mkdir(parents=True,exist_ok=True)
    paths={k:PROJECT/v['path'] for k,v in config['inputs'].items()}
    for k,path in paths.items():assert path.is_file() and sha(path)==config['inputs'][k]['sha256'],f'Input identity mismatch: {k}'
    primary=PROJECT/config['primary_daily_path'];assert sha(primary)==config['primary_daily_sha256']
    daily=pd.read_csv(primary,float_precision='round_trip');assert daily.fixing_date.is_unique
    for col,n in [('daily_fd_log',config['expected_available_dates'])]:assert int(daily[col].notna().sum())==n
    assert int(daily.is_interpolated.sum())==config['expected_interpolated_dates']
    assert int(daily.is_short_segment_fill.sum())==config['expected_short_segment_dates']
    np.testing.assert_allclose(daily.daily_fd_bp,daily.daily_fd_log*config['bp_per_log_unit'],atol=1e-8,equal_nan=True)
    valid=daily.daily_fd_log.notna()
    np.testing.assert_allclose(daily.loc[valid,'daily_fd_log'],np.log(daily.loc[valid,'actual_fixing_usdcny']/daily.loc[valid,'predicted_fixing_usdcny']),atol=1e-12)
    source=pd.read_csv(paths['canonical_panel'],float_precision='round_trip',low_memory=False)
    base_config=json.loads(paths['base_config'].read_text())
    shared=load_module(paths['shared_constructor'],'primary_fd_shared')
    helpers=load_module(paths['cumulative_helpers'],'primary_fd_helpers')
    assert shared.PANEL==paths['canonical_panel']
    cal=daily_calendar(daily=daily,panel=source,max_horizon=base_config['max_horizon_fixing_days'])
    panels={};summaries={};ledger=None
    for measure in ['net','daily_absolute']:
        panel=helpers.make_panel(shared=shared,daily=cal,base_config=base_config,treatment='primary_interpolated',accumulation=measure)
        if ledger is None:ledger=helpers.interval_annotations(panel=panel,daily=cal)
        extra=[col for col in ledger if col not in panel]
        panel=panel.merge(ledger[['interval_id']+extra],on='interval_id',how='left',validate='many_to_one')
        panel['fd_measure']=measure;panels[measure]=panel
        print('Constructed',measure,flush=True)
    intensity=panels['daily_absolute'].copy();intensity['fd_measure']='daily_absolute_intensity'
    for unit in ['log','bp']:
        intensity[f'cumulative_fd_intensity_{unit}_per_fixing_day']=intensity_values(cumulative=intensity[f'cumulative_fd_{unit}'],expected_days=intensity.interval_expected_days,complete=intensity.interval_is_complete)
    intensity['intensity_is_defined']=intensity.cumulative_fd_intensity_bp_per_fixing_day.notna()
    intensity['intensity_status']=np.select([intensity.interval_expected_days.eq(0).fillna(False).to_numpy(bool),intensity.cumulative_fd_bp.isna(),intensity.interval_expected_days.isna()],['zero_length_interval','missing_cumulative_fd','missing_interval_length'],default='defined')
    panels['daily_absolute_intensity']=intensity
    save_table(ledger,out/'interval_ledger.csv.gz')
    for name,panel in panels.items():
        assert not panel.duplicated(KEY).any()
        column=config['variants'][name]['value_column'];defined=panel[column].notna()
        summaries[name]={'panel_rows':len(panel),'available_rows':int(defined.sum()),'missing_rows':int((~defined).sum()),'available_inherited_revision_rows':int((defined&panel.revision_event.eq(1)).sum()),'value_column':column,'unit':config['variants'][name]['unit'],'zero_length_rows':int(panel.interval_expected_days.eq(0).sum())}
        save_table(panel,out/name/'cumulative_fd_panel.csv.gz')
    daily_info={'calendar_dates':len(daily),'available_dates':int(daily.daily_fd_log.notna().sum()),'remaining_gaps':int(daily.daily_fd_log.isna().sum()),'interpolated_dates':int(daily.is_interpolated.sum()),'short_segment_dates':int(daily.is_short_segment_fill.sum()),'start':daily.fixing_date.min(),'end':daily.fixing_date.max(),'path':str(primary.relative_to(PROJECT)),'sha256':sha(primary)}
    save_table(daily.loc[daily.daily_fd_log.isna(),['fixing_date','missing_reason_before']],PRESET/'output/daily_fd_missing_dates.csv')
    save_table(codebook({'daily_primary':daily,'interval_ledger':ledger,**panels},helpers.DEFINITIONS),out/'codebook.csv')
    results={'spec_id':config['spec_id'],'daily_primary':daily_info,'cumulative_versions':summaries,'interval_rule':config['interval_rule'],'daily_model_refit':False,'regression_refit':False,'independent_validation':'pending'}
    save_json(out/'results.json',results)
    registry={'spec_id':'sole_primary_daily_fd','active_primary_versions':['interpolated_short_segment_filled'],'primary':{'version':'interpolated_short_segment_filled','path':daily_info['path'],'sha256':daily_info['sha256']},'available_dates':daily_info['available_dates'],'remaining_missing_dates':daily_info['remaining_gaps'],'appendix_registry':str((PRESET/'appendix/relocation_registry.json').relative_to(PROJECT)),'interpretation':'Retrospective in-sample and interpolation information retained; not a real-time surprise.'}
    # Compatibility field for the existing FD20 builder; it is an alias of the same sole primary.
    registry['interpolated']={**registry['primary'],'alias_of':'primary','not_an_additional_version':True}
    save_json(PRESET/'config/daily_fd_version_selection.json',registry)
    save_json(out/'active_versions.json',{'daily_primary':registry['primary'],'cumulative':{k:{'path':str((out/k/'cumulative_fd_panel.csv.gz').relative_to(PROJECT)),'sha256':sha(out/k/'cumulative_fd_panel.csv.gz'),**config['variants'][k]} for k in config['variants']}})
    metadata={'generated_at_utc':datetime.now(timezone.utc).isoformat(),'actual_command':[sys.executable,str(Path(__file__).resolve()),'--config',str(config_path)],'effective_config':config,'base_config':base_config,'input_sha256':{str(p.relative_to(PROJECT)):sha(p) for p in [primary,*paths.values()]},'code_sha256':{str(p.relative_to(PROJECT)):sha(p) for p in [Path(__file__).resolve(),paths['shared_constructor'],paths['cumulative_helpers']]},'config_sha256':sha(config_path),'runtime':{'python':platform.python_version(),'executable':sys.executable,'numpy':np.__version__,'pandas':pd.__version__},'environment_lock':'No resolved lock or root Git checkout; observed runtime recorded.','randomness':'none','stage':'daily bytes adopted; cumulative reconstruction only; no fitting','output_sha256':{str(p.relative_to(PROJECT)):sha(p) for p in out.rglob('*') if p.is_file() and p.name not in ['run_metadata.json']},'independent_validation':'pending'}
    save_json(out/'run_metadata.json',metadata)
    report=['# 当前 FD：唯一每日 primary 与三种累计指标','',f'每日 primary：**{daily_info["available_dates"]:,} 天有效，{daily_info["remaining_gaps"]} 天缺失**。包含 {daily_info["short_segment_dates"]} 条短段残差填补与 {daily_info["interpolated_dates"]} 条插值。','', '[每日数据](../output/daily_fd_primary.csv)','', '| 累计指标 | 有效记录 | 定义 |','|---|---:|---|']
    descriptions={'net':'每日有符号 FD 求和，允许正负抵消','daily_absolute':'每日先取绝对值，再求和','daily_absolute_intensity':'Daily Absolute / 区间预期定盘天数；零长度或累计缺失时仍缺失'}
    for name,v in summaries.items():report.append(f'| [{name}](output/{name}/cumulative_fd_panel.csv.gz) | {v["available_rows"]:,} | {descriptions[name]} |')
    report+=['','三个表都包含同样的机构—目标—观察日记录，包括未调整预测的记录。以上可用数量不是回归样本量。','', '日度模型和既有回归没有重新估计。旧版本位于 ../appendix/retired_versions/，属于历史附录。','', '构建：`python ../code/build_primary_fd.py`；独立核对：`python ../code/verify_primary_fd.py`。']
    (PRESET/'Cumulative FD Variants/README.md').write_text('\n'.join(report)+'\n')
    return results


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--config',type=Path,default=DEFAULT_CONFIG);args=parser.parse_args()
    print(json.dumps(build(args.config.resolve()),ensure_ascii=False,indent=2))
