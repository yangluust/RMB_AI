#!/usr/bin/env python3
"""MSE -> cell raw RMSE -> FE-adjusted RMSE; specification in ../README.md."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[1]


def digest(path: Path) -> str:
    h = sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def summarize_rmse(*, data: pd.DataFrame, groups: list[str]) -> pd.DataFrame:
    result = data.groupby(groups, observed=True).agg(
        mse_bp2=('squared_error_bp2', 'mean'), observations=('squared_error_bp2', 'size'),
        institutions=('company', 'nunique'), targets=('target_id', 'nunique'),
        fixing_dates=('date', 'nunique'), revision_events=('revision_event', 'sum'),
    ).reset_index()
    result['rmse_raw_bp'] = np.sqrt(result['mse_bp2'])
    result['nonrevision_rows'] = result['observations'] - result['revision_events']
    if not np.isfinite(result['rmse_raw_bp']).all():
        raise ValueError('Non-finite raw cell RMSE')
    return result


def adjust_rmse(*, cells: pd.DataFrame, display: str, controls: list[str],
                model: str, output: Path, tolerance: float) -> tuple[pd.DataFrame, dict]:
    """Weighted dummy WLS; marginal means use a common pooled nuisance distribution."""
    n = len(cells)
    parts = [np.ones((n, 1))]
    terms = ['Intercept']
    slices, levels = {}, {}
    for key in controls + [display]:
        levels[key] = sorted(cells[key].unique())
        codes = pd.Categorical(cells[key], categories=levels[key]).codes
        dummy = np.eye(len(levels[key]))[codes, 1:]
        start = sum(p.shape[1] for p in parts)
        slices[key] = slice(start, start + dummy.shape[1])
        parts.append(dummy)
        terms.extend(f'{key}[{level}]' for level in levels[key][1:])
    x = np.column_stack(parts)
    y = cells['rmse_raw_bp'].to_numpy()
    weights = cells['observations'].to_numpy(dtype=float)
    sw = np.sqrt(weights / weights.sum())
    xw, yw = x * sw[:, None], y * sw
    beta, _, rank, _ = np.linalg.lstsq(xw, yw, rcond=None)
    if rank != x.shape[1]:
        raise ValueError(f'{model}: FE design is not full rank')
    # Independent normal-equation solution checks the QR/SVD least-squares result.
    reference = np.linalg.solve(xw.T @ xw, xw.T @ yw)
    max_difference = float(np.max(np.abs(x @ beta - x @ reference)))
    orthogonality = float(np.max(np.abs(xw.T @ (yw - xw @ beta))))
    if max_difference > tolerance or orthogonality > tolerance:
        raise ValueError(f'{model}: independent WLS or residual check failed')
    pooled_design = np.average(x, weights=weights, axis=0)
    rows = []
    for level in levels[display]:
        counterfactual = pooled_design.copy()
        counterfactual[slices[display]] = 0
        index = levels[display].index(level)
        if index:
            counterfactual[slices[display].start + index - 1] = 1
        rows.append({display: level, 'rmse_fe_bp': float(counterfactual @ beta)})
    # No square root, clipping, or absolute value is applied after the FE regression.
    cells['fitted_rmse_bp'] = x @ beta
    cells['residual_rmse_bp'] = y - cells['fitted_rmse_bp']
    cells.to_csv(output / f'forecast_accuracy_{model}_rmse_cells_h252.csv', index=False)
    pd.DataFrame({'term': terms, 'coefficient_rmse_bp': beta}).to_csv(
        output / f'forecast_accuracy_{model}_coefficients.csv', index=False)
    result = pd.DataFrame(rows)
    if not np.isfinite(result['rmse_fe_bp']).all():
        raise ValueError(f'{model}: non-finite adjusted RMSE')
    diagnostics = {
        'dependent': 'cell rmse_raw_bp, computed as sqrt(cell mean squared error)',
        'controls': controls, 'display_effect': display, 'cell_count': n,
        'weights': 'underlying institution-target-date observation counts',
        'standardization': 'pooled observation-weighted distribution of nuisance FE',
        'design_columns': int(x.shape[1]), 'design_rank': int(rank),
        'reference_categories': {k: str(v[0]) for k, v in levels.items()},
        'independent_wls_max_fitted_difference_bp': max_difference,
        'weighted_residual_orthogonality_max': orthogonality,
        'negative_adjusted_nodes': result.loc[result.rmse_fe_bp.lt(0), display].astype(str).tolist(),
    }
    return result, diagnostics


def plot_quarter(*, quarter: pd.DataFrame, output: Path) -> None:
    x = np.arange(len(quarter))
    fig, ax = plt.subplots(figsize=(12, 7.25), dpi=200)
    vol_ax = ax.twinx()
    r = ax.plot(x, quarter.rmse_fe_bp, 'o-', color='#20252B', ms=4, lw=1.8,
                label='FE-adjusted RMSE')[0]
    v = vol_ax.plot(x, quarter.volatility_bp, 'o-', color='#2D6F9F', ms=3, lw=1.5,
                    label='Lagged 20-day FX volatility')[0]
    ticks = sorted(set(list(range(0, len(quarter), 2)) + [len(quarter) - 1]))
    ax.set_xticks(ticks, quarter.quarter.iloc[ticks], rotation=45, ha='right')
    ax.set_xlabel('Forecast-decision calendar quarter')
    ax.set_ylabel('FE-adjusted RMSE (log bp)')
    vol_ax.set_ylabel('Lagged 20-day FX volatility (bp)', color='#2D6F9F')
    vol_ax.tick_params(axis='y', colors='#2D6F9F')
    if quarter.rmse_fe_bp.min() >= 0:
        ax.set_ylim(bottom=0)
    else:
        ax.axhline(0, color='#999999', lw=.8)
    vol_ax.set_ylim(bottom=0)
    ax.grid(axis='y', alpha=.25)
    ax.legend([r, v], [r.get_label(), v.get_label()], frameon=False, loc='upper left')
    corr = quarter.rmse_fe_bp.corr(quarter.volatility_bp)
    ax.text(.98, .94, f'Corr = {corr:.2f} ({len(quarter)} quarters)', transform=ax.transAxes, ha='right')
    fig.suptitle('USD/CNY Forecast Accuracy across Observation Quarters', x=.09,
                 y=.97, ha='left', fontsize=20, fontweight='bold', color='#17365D')
    fig.text(.09, .105, 'Meeting-based RMSE-first specification; descriptive association only.',
             fontsize=10, color='#A33A2B')
    fig.text(.09, .025, 'Cell MSE -> raw RMSE -> weighted regression on institution, horizon and quarter FE.\n'
             'Quarter estimates use a common pooled institution/horizon mix. No square root after FE adjustment.\n'
             'Nonrevisions retained; volatility is averaged across unique observation dates within each quarter.',
             fontsize=9, color='#596579')
    fig.subplots_adjust(left=.10, right=.88, bottom=.31, top=.87)
    for ext in ['png', 'pdf']:
        fig.savefig(output / f'forecast_accuracy_across_quarters_h252.{ext}', bbox_inches='tight')
    plt.close(fig)


def plot_horizon(*, horizon: pd.DataFrame, output: Path) -> None:
    colors = {'low': ('#2D6283', 'o', 'Low (bottom 25%)'),
              'mid': ('#8A9099', 's', 'Mid (middle 50%)'),
              'high': ('#C74D4D', '^', 'High (top 25%)')}
    fig, ax = plt.subplots(figsize=(12, 7.25), dpi=200)
    for state, (color, marker, label) in colors.items():
        sub = horizon.loc[horizon.volatility_state.eq(state)].sort_values('horizon_month_21d')
        ax.plot(sub.horizon_month_21d, sub.rmse_fe_bp, color=color, marker=marker,
                lw=1.8, ms=5, label=label)
    ax.set_xlim(12.35, .65)
    ax.set_xticks(range(12, 0, -1))
    if horizon.rmse_fe_bp.min() >= 0:
        ax.set_ylim(bottom=0)
    else:
        ax.axhline(0, color='#999999', lw=.8)
    ax.set_xlabel('Horizon (21 fixing-day months)')
    ax.set_ylabel('FE-adjusted RMSE (log bp)')
    ax.grid(axis='y', alpha=.25)
    ax.spines[['top', 'right']].set_visible(False)
    ax.legend(frameon=False)
    fig.suptitle('USD/CNY Forecast Accuracy by Horizon and FX State', x=.09,
                 y=.97, ha='left', fontsize=19, fontweight='bold', color='#17365D')
    fig.text(.09, .105, 'Meeting-based RMSE-first specification; descriptive comparison only.',
             fontsize=10, color='#A33A2B')
    fig.text(.09, .025, 'Cell MSE -> raw RMSE -> weighted regression on institution/quarter FE and horizon-state effects.\n'
             'Each node uses a common pooled institution/quarter mix. No square root after FE adjustment.\n'
             'Observation-date volatility states; 21 fixing-day horizon bins; nonrevisions retained.',
             fontsize=9, color='#596579')
    fig.subplots_adjust(left=.10, right=.97, bottom=.28, top=.87)
    for ext in ['png', 'pdf']:
        fig.savefig(output / f'forecast_accuracy_by_horizon_volatility_h252.{ext}', bbox_inches='tight')
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', type=Path, default=BASE / 'config/forecast_accuracy.json')
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding='utf-8'))
    input_path = ROOT / config['input_panel']
    output = BASE / 'output'
    input_hash_before = digest(input_path)
    required = ['date', 'company', 'target_id', 'target_fixing_date', 'forecast_log',
        'horizon_fixing_days', 'horizon_month_21d', 'revision_event', 'risk_set_observed',
        'px_close_1d_volatility_20d_lag1_fixing_day', 'institution_fe_id',
        'time_fe_quarter_id', 'horizon_month_21d_fe_id', 'central_parity_usdcny']
    panel = pd.read_csv(input_path, usecols=required, low_memory=False)
    panel['date'] = pd.to_datetime(panel['date'])
    panel['target_fixing_date'] = pd.to_datetime(panel['target_fixing_date'])
    fixing = panel[['date', 'central_parity_usdcny']].drop_duplicates()
    if fixing.date.duplicated().any():
        raise ValueError('Target fixing map is not unique')
    fixing = fixing.rename(columns={'date': 'target_fixing_date', 'central_parity_usdcny': 'target_level_usdcny'})
    panel = panel.loc[panel.horizon_fixing_days.le(config['max_horizon_fixing_days']) & panel.risk_set_observed.eq(True)].copy()
    panel = panel.merge(fixing, on='target_fixing_date', how='left', validate='many_to_one')
    unmatched = sorted(panel.loc[panel.target_level_usdcny.isna(), 'target_fixing_date'].dropna().unique())
    vol_col = config['volatility_source']
    panel = panel.loc[panel.target_level_usdcny.notna() & panel.forecast_log.notna() & panel[vol_col].notna()].copy()
    if panel.empty or panel.duplicated(['date', 'company', 'target_id']).any():
        raise ValueError('Empty sample or duplicate sample keys')
    if not panel.target_level_usdcny.gt(0).all():
        raise ValueError('Nonpositive target fixing')
    panel['forecast_error_bp'] = 10000 * (np.log(panel.target_level_usdcny) - panel.forecast_log)
    panel['squared_error_bp2'] = panel.forecast_error_bp ** 2
    panel['quarter'] = panel.date.dt.to_period('Q').astype(str)
    for label, identifier in [('company', 'institution_fe_id'), ('quarter', 'time_fe_quarter_id'),
                               ('horizon_month_21d', 'horizon_month_21d_fe_id')]:
        if panel.groupby(label)[identifier].nunique().ne(1).any() or panel.groupby(identifier)[label].nunique().ne(1).any():
            raise ValueError(f'FE definition mismatch: {label}')
    dates = panel[['date', 'quarter', vol_col]].drop_duplicates()
    if dates.date.duplicated().any():
        raise ValueError('Observation-date volatility is not unique')
    q25, q75 = dates[vol_col].quantile(config['volatility_state_quantiles'])
    panel['volatility_state'] = np.select([panel[vol_col].le(q25), panel[vol_col].gt(q75)], ['low', 'high'], default='mid')
    panel['horizon_state'] = panel.horizon_month_21d.astype(int).astype(str).str.zfill(2) + '_' + panel.volatility_state
    output.mkdir(parents=True, exist_ok=True)
    quarter_cells = summarize_rmse(data=panel, groups=config['quarter_model']['aggregation'])
    quarter_effects, quarter_diagnostics = adjust_rmse(cells=quarter_cells, display='quarter',
        controls=config['quarter_model']['controls'], model='quarter', output=output, tolerance=config['validation_tolerance_bp'])
    quarter = summarize_rmse(data=panel, groups=['quarter']).merge(quarter_effects, on='quarter', validate='one_to_one')
    vol = dates.groupby('quarter')[vol_col].mean().mul(10000).rename('volatility_bp').reset_index()
    quarter = quarter.merge(vol, on='quarter', validate='one_to_one')
    horizon_cells = summarize_rmse(data=panel, groups=config['horizon_model']['aggregation'])
    horizon_effects, horizon_diagnostics = adjust_rmse(cells=horizon_cells, display='horizon_state',
        controls=config['horizon_model']['controls'], model='horizon', output=output, tolerance=config['validation_tolerance_bp'])
    horizon_effects['horizon_month_21d'] = horizon_effects.horizon_state.str.split('_').str[0].astype(int)
    horizon_effects['volatility_state'] = horizon_effects.horizon_state.str.split('_').str[1]
    horizon = summarize_rmse(data=panel, groups=['horizon_month_21d', 'volatility_state']).merge(
        horizon_effects.drop(columns='horizon_state'), on=['horizon_month_21d', 'volatility_state'], validate='one_to_one')
    for table in [quarter, horizon]:
        table['rmse_bp'] = table.rmse_fe_bp  # compatibility alias; primary series is now adjusted
    quarter.to_csv(output / 'forecast_accuracy_across_quarters_h252.csv', index=False)
    horizon.to_csv(output / 'forecast_accuracy_by_horizon_volatility_h252.csv', index=False)
    plot_quarter(quarter=quarter, output=output)
    plot_horizon(horizon=horizon, output=output)
    source_unchanged = digest(input_path) == input_hash_before
    if not source_unchanged:
        raise ValueError('Input changed during run')
    evidence = Path(config['meeting_evidence']['transcript_path'])
    metadata = {
        'spec_id': config['spec_id'], 'generated_at_utc': datetime.now(timezone.utc).isoformat(),
        'effective_config': config, 'command': f'{sys.executable} "{Path(__file__).relative_to(ROOT)}" --config "{args.config}"',
        'python_version': sys.version, 'platform': platform.platform(),
        'packages': {'numpy': np.__version__, 'pandas': pd.__version__, 'matplotlib': matplotlib.__version__},
        'input': {'path': str(input_path.relative_to(ROOT)), 'sha256': input_hash_before},
        'meeting_evidence': {'path': str(evidence), 'sha256': digest(evidence), 'review_method': 'read existing machine transcript and meeting debrief; no new audio transcription'},
        'sample': {'rows': len(panel), 'institutions': int(panel.company.nunique()), 'targets': int(panel.target_id.nunique()),
                   'date_min': str(panel.date.min().date()), 'date_max': str(panel.date.max().date()),
                   'nonrevision_rows': int(panel.revision_event.eq(0).sum())},
        'target_realization': {'source': config['target_level_source'], 'unmatched_target_dates_excluded': [str(pd.Timestamp(v).date()) for v in unmatched]},
        'volatility_state_cutoffs': {'q25': float(q25), 'q75': float(q75)},
        'quarter_rows': len(quarter), 'horizon_state_rows': len(horizon),
        'models': {'quarter': quarter_diagnostics, 'horizon': horizon_diagnostics},
        'validation': {'source_panel_unchanged': source_unchanged, 'raw_rmse_finite': True,
                       'adjusted_rmse_finite': True, 'no_sqrt_after_fe': True, 'fe_mapping_checked': True},
        'code_sha256': digest(Path(__file__)), 'config_sha256': digest(args.config),
        'limitations': ['Meeting interpretation, not verified author algorithm', 'OLS on RMSE does not mathematically guarantee nonnegative adjusted values; negative nodes are preserved',
                       'Target fixing benchmark is inherited from active FE panel; no new independent benchmark verification',
                       'No project Git repository or resolved environment lock is available'],
    }
    (output / 'forecast_accuracy_metadata.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    artifacts = [(input_path, 'input'), (args.config, 'config'), (Path(__file__), 'code'), (BASE / 'README.md', 'specification')]
    artifacts.extend((p, 'generated') for p in output.iterdir() if p.is_file())
    pd.DataFrame([{'path': str(p.relative_to(ROOT)), 'sha256': digest(p), 'role': role} for p, role in artifacts]).sort_values('path').to_csv(BASE / 'SOURCE_MANIFEST.csv', index=False)
    print(json.dumps({'sample': metadata['sample'], 'models': metadata['models'], 'validation': metadata['validation']}, indent=2))


if __name__ == '__main__':
    main()
