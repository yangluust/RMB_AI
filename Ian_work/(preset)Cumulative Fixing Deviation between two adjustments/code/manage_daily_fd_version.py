"""Retire the gap daily primary and verify the selected filled primary; see the specification."""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import stat
import sys

import pandas as pd

PRESET = Path(__file__).resolve().parents[1]
ROOT = PRESET.parent
CONFIG = PRESET / 'config/daily_fd_version_selection.json'
OUT = PRESET / 'output/daily_version_selection'
HANDOFF = ROOT / 'docs/fd_daily_primary_selection_handoff.md'


def sha(path: Path) -> str:
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def save_json(*, path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=2) + '\n')


def load_config() -> dict:
    config = json.loads(CONFIG.read_text())
    assert config['scope'] == 'daily_only'
    assert config['active_primary_versions'] == ['in_sample_filled']
    assert config['primary']['path'] == 'output/in_sample_filled/daily_residuals.csv'
    assert config['preserve_cumulative_and_regression_outputs']
    assert len(config['retired_daily_files']) == 3
    for row in config['retired_daily_files']:
        assert Path(row['source_path']).parent == Path('data')
        assert Path(row['archive_path']).parent == Path('archive/retired_daily_gap_version/data')
        assert Path(row['source_path']).name == Path(row['archive_path']).name
    return config


def archive_daily_files(*, config: dict) -> None:
    # Copy and verify every target before replacing any active-path regular file.
    for row in config['retired_daily_files']:
        source, target = PRESET / row['source_path'], PRESET / row['archive_path']
        assert source.is_file() and sha(source) == row['sha256']
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copy2(source, target)
        assert sha(target) == row['sha256'] and target.stat().st_size == row['size_bytes']
        target.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    for row in config['retired_daily_files']:
        source, target = PRESET / row['source_path'], PRESET / row['archive_path']
        if source.is_symlink():
            assert source.resolve() == target.resolve()
        else:
            assert sha(source) == sha(target) == row['sha256']
            source.unlink()
            source.symlink_to(os.path.relpath(target, source.parent))
    archive = PRESET / 'archive/retired_daily_gap_version'
    note = archive / 'README.md'
    if not note.exists():
        note.write_text('# Retired daily gap version\n\nThese three files are preserved historical daily artifacts. Their content hashes are unchanged. The sole current daily primary is output/in_sample_filled/daily_residuals.csv in the preset. Old data paths are compatibility links for existing cumulative/validation provenance. Do not use the retired daily gap version as a current primary or overwrite the archive.\n')


def verify(*, config: dict) -> dict:
    primary = PRESET / config['primary']['path']
    supplement = PRESET / config['supplement']['path']
    assert sha(primary) == config['primary']['sha256']
    assert sha(supplement) == config['supplement']['sha256']
    daily = pd.read_csv(primary)
    assert daily.fixing_date.is_unique
    assert daily.market_residual_fd_log.notna().all()
    assert (daily.actual_fixing_change_log - daily.predicted_fixing_change_log - daily.market_residual_fd_log).abs().max() < 1e-12
    meta = json.loads((primary.parent / 'diagnostics.json').read_text())
    assert meta['output_hashes']['daily_residuals.csv'] == sha(primary)
    supplemental = pd.read_csv(supplement)
    archived = []
    for row in config['retired_daily_files']:
        source, target = PRESET / row['source_path'], PRESET / row['archive_path']
        assert source.is_symlink() and source.resolve() == target.resolve()
        assert not os.path.isabs(os.readlink(source))
        assert sha(target) == sha(source) == row['sha256']
        assert target.stat().st_size == row['size_bytes']
        assert not target.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH)
        archived.append({**row, 'compatibility_link': os.readlink(source), 'archive_read_only': True})
    protected = json.loads((OUT / 'protection_before.json').read_text())['protected_files']
    for name, expected in protected.items():
        assert sha(ROOT / name) == expected, f'Existing content changed: {name}'
    retired_daily = pd.read_csv(PRESET / archived[0]['archive_path'])
    return {
        'status': 'passed', 'scope': 'daily_only', 'active_primary_versions': config['active_primary_versions'],
        'primary_path': config['primary']['path'], 'primary_daily_rows': len(daily),
        'primary_origin_counts': daily.residual_origin.value_counts().to_dict(),
        'primary_sha256': sha(primary), 'primary_values_unchanged': True,
        'supplement_path': config['supplement']['path'], 'supplement_available_dates': int(supplemental.daily_fd_bp.notna().sum()),
        'supplement_values_unchanged': True, 'retired_daily_rows_in_archive': len(retired_daily),
        'archived_objects': archived, 'active_regular_gap_daily_files': 0,
        'protected_existing_contents_unchanged': len(protected),
        'estimation_rerun': False, 'cumulative_outputs_changed': False, 'regression_outputs_changed': False}


def write_reports(*, results: dict) -> None:
    r = results
    lines = ['# Current daily FD', '',
             '**One primary version: in-sample residual filled.**', '',
             f"The primary contains {r['primary_daily_rows']} daily FD observations. Its existing values and information-timing labels are unchanged.", '',
             '[Open the primary daily data](output/in_sample_filled/daily_residuals.csv).', '',
             f"The separate [interpolation supplement](Daily%20FD%20Interpolation/README.md) remains available with {r['supplement_available_dates']} valid daily dates. It is based on the same filled primary and keeps explicit inserted-point flags.", '',
             f"The former gap daily primary ({r['retired_daily_rows_in_archive']} dates), its diagnostics and segment audit have been [archived](archive/retired_daily_gap_version/README.md). Old paths are compatibility references for preserved result provenance. They are not current daily-version choices.", '',
             'This cleanup affects daily-version ownership only. Existing cumulative FD, regression results and raw inputs are preserved. No estimator or cumulative construction ran.', '',
             'Current selection: config/daily_fd_version_selection.json. Specification: docs/daily_fd_version_selection.md. Actual retirement and file-protection checks: output/daily_version_selection/.', '',
             'Read-only verification:', '', '```bash', 'python code/manage_daily_fd_version.py', '```']
    (PRESET / 'DAILY_FD.md').write_text('\n'.join(lines) + '\n')
    HANDOFF.write_text('\n'.join(['# Daily FD primary selection', '',
                                'The user retired the gap daily primary on 2026-10-08 and retained the in-sample residual filled primary.', '',
                                f"Current primary: `{r['primary_path']}`, with {r['primary_daily_rows']} observations. Existing values are unchanged. The interpolation supplement remains separate, with {r['supplement_available_dates']} available dates.", '',
                                f"The {len(r['archived_objects'])} gap daily artifacts are archived byte-for-byte under preset/archive/retired_daily_gap_version/data/. Old paths contain relative compatibility links for frozen cumulative/validation identities. The archived artifacts are read-only; the gap-generating command is retired as a current daily entry point.", '',
                                'No raw inputs, current primary/supplement values, cumulative panels or regression results were changed. No model was rerun.', '',
                                'The scope is daily FD only; the existing cumulative/regression versions remain as previously stored. This retirement does not construct the two new accumulation definitions.', '',
                                'Current daily entry: preset/DAILY_FD.md. Selection and commands: config/daily_fd_version_selection.json and docs/daily_fd_version_selection.md. Actual numerical-content protection and retirement evidence: output/daily_version_selection/results.json and run_metadata.json.']) + '\n')


def refresh_manifest(*, config: dict) -> None:
    paths = [CONFIG, Path(__file__), PRESET / 'docs/daily_fd_version_selection.md', PRESET / 'DAILY_FD.md', HANDOFF,
             PRESET / config['primary']['path'], PRESET / config['supplement']['path']]
    paths += [PRESET / row['archive_path'] for row in config['retired_daily_files']]
    paths += [PRESET / 'archive/retired_daily_gap_version/README.md']
    paths += [p for p in OUT.rglob('*') if p.is_file() and p.name != 'SOURCE_MANIFEST.csv']
    rows = [{'path': os.path.relpath(path, OUT), 'sha256': sha(path), 'size_bytes': path.stat().st_size} for path in sorted(set(paths))]
    with (OUT / 'SOURCE_MANIFEST.csv').open('w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=['path', 'sha256', 'size_bytes'])
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true', help='Perform the explicitly authorized idempotent daily retirement.')
    args = parser.parse_args()
    config = load_config()
    if not args.apply:
        results = verify(config=config)
        print(json.dumps({key: results[key] for key in ['status', 'active_primary_versions', 'primary_daily_rows', 'supplement_available_dates', 'active_regular_gap_daily_files', 'protected_existing_contents_unchanged']}))
        return
    archive_daily_files(config=config)
    results = verify(config=config)
    save_json(path=OUT / 'results.json', value=results)
    write_reports(results=json.loads((OUT / 'results.json').read_text()))
    save_json(path=OUT / 'run_metadata.json', value={
        'generated_at_utc': datetime.now(timezone.utc).isoformat(), 'actual_command': sys.argv,
        'effective_config': config, 'config_sha256': sha(CONFIG), 'code_sha256': sha(Path(__file__)),
        'specification_sha256': sha(PRESET / 'docs/daily_fd_version_selection.md'),
        'runtime': {'python': sys.version, 'executable': sys.executable, 'pandas': pd.__version__, 'platform': platform.platform()},
        'environment_lock': None, 'git_checkout': (ROOT / '.git').exists(),
        'estimation': 'none', 'cumulative_construction': 'none', 'content_validation': results['status'],
        'output_sha256': {os.path.relpath(p, OUT): sha(p) for p in [OUT / 'results.json', PRESET / 'DAILY_FD.md', HANDOFF]}})
    refresh_manifest(config=config)
    print(json.dumps({key: results[key] for key in ['status', 'active_primary_versions', 'primary_daily_rows', 'supplement_available_dates', 'active_regular_gap_daily_files', 'protected_existing_contents_unchanged']}))


if __name__ == '__main__':
    main()
