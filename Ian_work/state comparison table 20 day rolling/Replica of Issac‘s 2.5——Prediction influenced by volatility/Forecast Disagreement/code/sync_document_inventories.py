"""Update only authorized documentation hashes; retain original inventory identities."""
import csv
import io
import json
import shutil
from datetime import datetime, timezone
from build_forecast_disagreement import ROOT, OUTPUT, sha256_file
from protection_audit import audit_protected_assets


def main():
    audit = OUTPUT / 'fe_change_audit'
    before = json.loads((audit / 'protection_before.json').read_text())['protected_files']
    specifications = [
        ('(preset)Cumulative Fixing Deviation between two adjustments/SOURCE_MANIFEST.csv',
         '(preset)Cumulative Fixing Deviation between two adjustments', {'../AGENTS.md'}),
        ('output/meeting_review_20261008/SOURCE_MANIFEST.csv', '.', {
            'output/meeting_review_20261008/教授要求_20261008.md',
            'output/meeting_review_20261008/教授要求_20261008.html',
            'docs/meeting_20261008_handoff.md'}),
    ]
    updates = {}
    for index, (name, base, allowed) in enumerate(specifications):
        live = ROOT / name
        snapshot = audit / 'manifest_snapshots' / f'inventory-{index}.csv'
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        if not snapshot.exists():
            if sha256_file(live) != before[name]:
                raise ValueError(f'Inventory already changed without a snapshot: {name}')
            shutil.copy2(live, snapshot)
        if sha256_file(snapshot) != before[name]:
            raise ValueError(f'Original inventory identity changed: {name}')
        with snapshot.open(encoding='utf-8-sig', newline='') as handle:
            reader = csv.DictReader(handle); fields = reader.fieldnames; rows = list(reader)
        changed = []
        for row in rows:
            if row['path'] not in allowed:
                continue
            path = ROOT / base / row['path']; digest = sha256_file(path)
            if row['sha256'] == digest:
                continue
            changed.append(row['path']); row['sha256'] = digest
            for field in ['bytes', 'size_bytes']:
                if field in row: row[field] = str(path.stat().st_size)
        buffer = io.StringIO(newline='')
        writer = csv.DictWriter(buffer, fieldnames=fields); writer.writeheader(); writer.writerows(rows)
        encoding = 'utf-8-sig' if snapshot.read_bytes().startswith(b'\xef\xbb\xbf') else 'utf-8'
        live.write_text(buffer.getvalue(), encoding=encoding, newline='')
        updates[name] = {'before_sha256': before[name], 'after_sha256': sha256_file(live),
                         'before_snapshot': str(snapshot.relative_to(ROOT)), 'path_base': base,
                         'updated_document_paths': changed,
                         'reason': 'User authorized related documentation updates; no scientific inventory row is changed'}
    (audit / 'authorized_manifest_updates.json').write_text(json.dumps({
        'updated_at_utc': datetime.now(timezone.utc).isoformat(), 'updates': updates}, ensure_ascii=False, indent=2)+'\n')
    print(audit_protected_assets(root=ROOT, audit_dir=audit))


if __name__ == '__main__': main()
