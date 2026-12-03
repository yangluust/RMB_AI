"""Check saved views against all protected source observations, without re-estimation."""
from datetime import datetime, timezone
import json
from pathlib import Path
import numpy as np
import pandas as pd
from build_presentation import BASE, ROOT, OUTPUT, digest, refresh_manifest, save_json


def main():
    metadata = json.loads((OUTPUT/'run_metadata.json').read_text())
    config = metadata['effective_config']
    sources = {name: ROOT/record['path'] for name,record in metadata['inputs'].items()}
    for name,path in sources.items():
        assert digest(path) == metadata['inputs'][name]['sha256'], f'Input changed: {name}'
    assert digest(BASE/'code/build_presentation.py') == metadata['code_sha256']
    assert digest(Path(__file__)) == metadata['supporting_code_sha256']['code/verify_presentation.py']
    assert digest(BASE/'config/presentation.json') == metadata['config_sha256']
    assert digest(BASE/'docs/specification.md') == metadata['specification_sha256']
    for name,expected in metadata['output_sha256'].items():
        assert digest(BASE/name) == expected, f'Output changed: {name}'
    quarter = pd.read_csv(OUTPUT/'quarterly_comparison.csv').set_index('quarter')
    assert len(quarter) == 24 and quarter.index.is_unique
    for source_name,field in [('quarter_disagreement','forecast_disagreement_fe_bp'),('quarter_accuracy','rmse_fe_bp')]:
        source = pd.read_csv(sources[source_name]).set_index('quarter')
        pd.testing.assert_series_equal(quarter[field],source[field].reindex(quarter.index))
    summary = pd.read_csv(OUTPUT/'case_summary.csv')
    plotted = pd.read_csv(OUTPUT/'case_forecasts.csv')
    original = pd.read_csv(sources['common_observations'])
    cells = pd.read_csv(sources['common_cells'])
    cells = cells.loc[cells.forecast_basis.eq('current')]
    assert summary.case_id.is_unique and summary.target_id.nunique() == 3 and summary.date.nunique() == 1
    assert not plotted.duplicated(['date','company','target_id']).any()
    assert set(plotted.case_id) == set(summary.case_id)
    checks = []
    for row,request in zip(summary.to_dict('records'),config['cases']):
        assert (row['case_id'],row['date'],row['target_id']) == (request['case_id'],request['observation_date'],request['target_id'])
        key = ['date','company','target_id']
        source = original.loc[original.date.eq(row['date']) & original.target_id.eq(row['target_id'])].sort_values(key).reset_index(drop=True)
        saved = plotted.loc[plotted.case_id.eq(row['case_id'])].sort_values(key).reset_index(drop=True)
        pd.testing.assert_frame_equal(saved[source.columns],source,check_exact=False,rtol=1e-12,atol=1e-9)
        assert len(source) == row['institutions'] >= config['minimum_institutions']
        level = source.forecast_log.map(np.exp)
        pd.testing.assert_series_equal(saved.forecast_level_usdcny,level.rename('forecast_level_usdcny'),rtol=1e-12,atol=1e-12)
        actual = source.target_level_usdcny.iloc[0]
        mean_log = source.forecast_log.sum()/len(source)
        center = np.exp(mean_log)
        errors = (np.log(actual)-source.forecast_log)*10000
        mse = errors.pow(2).mean()
        common = (np.log(actual)-mean_log)*10000
        variance = (source.forecast_log-mean_log).pow(2).mean()*1e8
        computed = dict(forecast_center_usdcny=center,actual_target_usdcny=actual,
            observation_fixing_usdcny=source.central_parity_usdcny.iloc[0],
            forecast_p10_usdcny=level.quantile(config['central_interval_quantiles'][0]),
            forecast_p90_usdcny=level.quantile(config['central_interval_quantiles'][1]),
            center_realization_gap_usdcny=center-actual,disagreement_raw_bp=source.forecast_log.std(ddof=1)*10000,
            rmse_raw_bp=np.sqrt(mse),population_variance_bp2=variance,common_error_bp=common,
            common_squared_error_bp2=common**2,mse_bp2=mse,common_error_share=common**2/mse,
            forecast_above_realization_share=level.gt(actual).mean())
        for field,value in computed.items():
            assert np.isclose(row[field],value,rtol=1e-12,atol=1e-7), f'{row["case_id"]}: {field}'
        reference = cells.loc[cells.date.eq(row['date']) & cells.target_id.eq(row['target_id'])]
        assert len(reference) == 1 and int(reference.institutions.iloc[0]) == len(source)
        assert row['horizon_month_21d'] == int(reference.horizon_month_21d.iloc[0])
        assert row['target_fixing_date'] == source.target_fixing_date.iloc[0]
        for field in ['target_level_usdcny','central_parity_usdcny','target_fixing_date']:
            assert source[field].nunique() == 1
        assert np.isclose(row['disagreement_raw_bp'],reference.dispersion_bp.iloc[0],atol=1e-7,rtol=1e-12)
        assert np.isclose(row['rmse_raw_bp'],reference.rmse_bp.iloc[0],atol=1e-7,rtol=1e-12)
        assert np.allclose(errors,source.forecast_error_bp,atol=1e-7,rtol=1e-12)
        assert np.isclose(mse,variance+common**2,atol=1e-7,rtol=1e-12)
        checks.append({'case_id':row['case_id'],'institutions':len(source),'target_id':row['target_id'],
            'accounting_difference_bp2':float(abs(mse-variance-common**2))})
    assert len(plotted) == int(summary.institutions.sum())
    results = json.loads((OUTPUT/'results.json').read_text())
    pd.testing.assert_frame_equal(pd.DataFrame(results['cases']),summary,check_exact=False,rtol=1e-12,atol=1e-7)
    assert results['quarters'] == len(quarter)
    for result_field,field in [('highlight_disagreement_bp','forecast_disagreement_fe_bp'),('highlight_rmse_bp','rmse_fe_bp')]:
        assert np.isclose(results[result_field],quarter.loc[config['highlight_quarter'],field],rtol=1e-12,atol=1e-9)
    codebook = pd.read_csv(OUTPUT/'codebook.csv')
    for name,table in [('quarterly_comparison',quarter.reset_index()),('case_summary',summary),('case_forecasts',plotted)]:
        records = codebook.loc[codebook.table.eq(name)]
        assert set(records.field) == set(table.columns) and records.rows.eq(len(table)).all()
        for record in records.itertuples():
            assert record.missing == table[record.field].isna().sum() and record.unique == table[record.field].nunique()
    for name in ['README.md','docs/handoff.md','docs/specification.md']:
        assert not any('\u4e00' <= char <= '\u9fff' for char in (BASE/name).read_text()), f'Non-English document: {name}'
    baseline = json.loads((OUTPUT/'audit/protection_before.json').read_text())['protected_scientific_assets']
    for name,expected in baseline.items():
        assert digest(ROOT/name) == expected, f'Protected asset changed: {name}'
    audit = {'status':'passed','checked_at_utc':datetime.now(timezone.utc).isoformat(),
        'verifier_sha256':digest(Path(__file__)),'build_metadata_sha256':digest(OUTPUT/'run_metadata.json'),
        'quarterly_values_equal_authoritative_results':True,'all_source_institutions_and_columns_retained':True,
        'raw_case_measures_independently_recomputed':True,'case_keys_and_foreign_keys_valid':True,
        'actual_data_codebook_verified':True,'english_documents_verified':True,
        'protected_scientific_assets_unchanged':len(baseline),'cases':checks,'visual_inspection':metadata['visual_inspection']}
    save_json(path=OUTPUT/'independent_validation.json',value=audit)
    refresh_manifest(files=sources)
    print(json.dumps(audit,indent=2))


if __name__ == '__main__':main()
