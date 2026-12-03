"""Keep scientific assets frozen while permitting declared documentation inventories."""
import csv
import hashlib
import json
from pathlib import Path


def digest(path):
    with Path(path).open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def audit_protected_assets(*, root, audit_dir):
    before = json.loads((audit_dir / 'protection_before.json').read_text())['protected_files']
    registry_path = audit_dir / 'authorized_manifest_updates.json'
    registry = json.loads(registry_path.read_text())['updates'] if registry_path.exists() else {}
    allowed = {
        '(preset)Cumulative Fixing Deviation between two adjustments/SOURCE_MANIFEST.csv': {'../AGENTS.md'},
        'output/meeting_review_20261008/SOURCE_MANIFEST.csv': {
            'output/meeting_review_20261008/教授要求_20261008.md',
            'output/meeting_review_20261008/教授要求_20261008.html',
            'docs/meeting_20261008_handoff.md',
        },
    }
    unchanged = 0
    authorized = []
    for name, expected in before.items():
        actual = digest(root / name)
        if actual == expected:
            unchanged += 1
            continue
        record = registry.get(name)
        if name not in allowed or not record or record['before_sha256'] != expected or record['after_sha256'] != actual:
            raise ValueError(f'Unrelated protected asset changed: {name}')
        archived = root / record['before_snapshot']
        if digest(archived) != expected:
            raise ValueError(f'Inventory snapshot changed: {name}')
        def rows(path):
            with path.open(encoding='utf-8-sig', newline='') as handle:
                return {row['path']: row for row in csv.DictReader(handle)}
        old, new = rows(archived), rows(root / name)
        if old.keys() != new.keys():
            raise ValueError(f'Inventory membership changed: {name}')
        changed = {key for key in old if old[key] != new[key]}
        if changed != set(record['updated_document_paths']) or not changed.issubset(allowed[name]):
            raise ValueError(f'Undeclared inventory rows changed: {name}')
        for key in changed:
            document = root / record['path_base'] / key
            if digest(document) != new[key]['sha256']:
                raise ValueError(f'Current documentation hash mismatch: {document}')
            for field in old[key]:
                if field not in {'sha256', 'bytes', 'size_bytes'} and old[key][field] != new[key][field]:
                    raise ValueError(f'Inventory semantics changed: {name}, {key}')
        authorized.append(name)
    return {'protected_other_assets_unchanged': unchanged,
            'authorized_document_inventory_updates': authorized,
            'original_protection_record_preserved': True}
