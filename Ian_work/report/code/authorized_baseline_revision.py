"""Explicit authorization, archive resolution and unchanged-input checks for the baseline revision."""
from pathlib import Path
import hashlib,json
PROJECT=Path(__file__).resolve().parents[2]
CONTRACT=PROJECT/'config/baseline_basket_zero_expansion.json'
def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def check_revision_protection():
    c=json.loads(CONTRACT.read_text()); r=json.loads((PROJECT/c['protected_manifest']).read_text())['files']
    bad=[name for name,digest in r.items() if not (PROJECT/name).is_file() or sha(PROJECT/name)!=digest]
    if bad:raise ValueError(f'Unchanged-source protection failure: {bad[:8]}')
    return len(r)
def resolve_historical(path,expected):
    path=Path(path)
    if path.is_file() and sha(path)==expected:return path
    c=json.loads(CONTRACT.read_text()); base=PROJECT/c['snapshot']/'before'
    manifest=json.loads((PROJECT/c['before_manifest']).read_text())
    if path.is_relative_to(PROJECT):
        rel=str(path.relative_to(PROJECT)); candidate=base/rel
        if manifest.get(rel)==expected and candidate.is_file() and sha(candidate)==expected:return candidate
    for name,digest in manifest.items():
        if digest==expected:
            candidate=base/name
            if candidate.is_file() and sha(candidate)==expected:return candidate
    raise ValueError(f'No exact preserved execution identity for {path}')
