"""Resolve immutable execution identities after explicitly recorded maintenance."""
from hashlib import sha256
import json
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
MAP = PROJECT / 'archive/z_freshness_sync_20261007/identity_map.json'
OLD_PRESET = 'preset：Cumulative Fixing Deviation between two adjustments'
NEW_PRESET = '(preset)Cumulative Fixing Deviation between two adjustments'
APPENDIX_MAP = PROJECT / NEW_PRESET / 'appendix/relocation_registry.json'

def appendix_records():
    return json.loads(APPENDIX_MAP.read_text()) if APPENDIX_MAP.exists() else {}

def current_path(path):
    original = Path(path)
    if original.exists():
        return original
    converted = Path(str(path).replace(OLD_PRESET, NEW_PRESET))
    absolute = converted if converted.is_absolute() else PROJECT / converted
    # Existing newly adopted files retain their authority; only missing retired paths relocate.
    if absolute.exists():
        return converted
    records = appendix_records()
    entry = records.get('files', {}).get(str(absolute))
    if entry:
        relocated = Path(entry['archive_path'])
        return relocated if converted.is_absolute() else relocated.relative_to(PROJECT)
    for old, new in sorted(records.get('prefixes', {}).items(), key=lambda item: -len(item[0])):
        try:
            suffix = absolute.relative_to(old)
        except ValueError:
            continue
        relocated = Path(new) / suffix
        return relocated if converted.is_absolute() else relocated.relative_to(PROJECT)
    return converted

def digest(path):
    with Path(path).open('rb') as handle:
        return __import__('hashlib').file_digest(handle, 'sha256').hexdigest()

def execution_source(path, expected):
    path = Path(path).resolve()
    if path.is_file() and digest(path) == expected:
        return path
    live = current_path(path)
    if live.is_file() and digest(live) == expected:
        return live
    records = json.loads(MAP.read_text()) if MAP.exists() else {}
    appendix = appendix_records()
    retired = appendix.get('files', {}).get(str(path), {})
    candidates = [
        appendix.get('execution_snapshots', {}).get(str(path), {}).get(expected),
        retired.get('archive_path') if retired.get('sha256') == expected else None,
        records.get(str(path), {}).get(expected), records.get(str(live), {}).get(expected),
    ]
    for archived in candidates:
        if archived:
            candidate = current_path(archived)
            if candidate.is_file() and digest(candidate) == expected:
                return candidate
    raise AssertionError(f'Execution identity unavailable: {path} ({expected})')
