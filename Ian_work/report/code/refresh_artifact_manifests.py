"""Maintain live manifests and explicit immutable execution-source aliases."""
import csv
import json
from pathlib import Path
from artifact_identity import current_path,digest,execution_source

PROJECT=Path(__file__).resolve().parents[2]
EXTERNAL=PROJECT.parent/(PROJECT.name+' availability audit')
PRESET=PROJECT/'(preset)Cumulative Fixing Deviation between two adjustments'
ARCHIVE=PROJECT/'archive/z_freshness_sync_20261007'

def identity_map():
    records={}
    def add(source,snapshot):
        value=digest(snapshot)
        for path in [source,current_path(source)]:records.setdefault(str(path.resolve()),{})[value]=str(snapshot)
    for row in csv.DictReader((ARCHIVE/'SNAPSHOT_MANIFEST.csv').open()):add(Path(row['source']),ARCHIVE/row['path'])
    cleanup = ARCHIVE/'document_cleanup/record.json'
    if cleanup.exists():
        record = json.loads(cleanup.read_text())
        for row in record['archived_files'] + record['before_edits']:
            snapshot = Path(row['archive_path'])
            assert digest(snapshot) == row['sha256']
            add(Path(row['source_path']), snapshot)
    for snap in (ARCHIVE/'external_execution_before_rename').rglob('*'):
        if snap.is_file():add(EXTERNAL/snap.relative_to(ARCHIVE/'external_execution_before_rename'),snap)
    previous=PRESET/'archive/preset_freshness_before_update'
    for snap in previous.rglob('*'):
        if not snap.is_file() or snap.name in {'README.md','SNAPSHOT_MANIFEST.csv'}:continue
        relative=snap.relative_to(previous)
        source=PROJECT/Path(*relative.parts[1:]) if relative.parts[0]=='project' else PRESET/relative
        add(source,snap)
    tp=PROJECT/'Two-Part Process Validation/output/fd_version_reruns'
    for name,expected in json.loads((tp/'entrypoint_original_hashes.json').read_text()).items():
        snapshot=tp/'entrypoints_before_version_routing'/Path(name).name
        assert digest(snapshot)==expected
        add(PROJECT/name,snapshot)
    (ARCHIVE/'identity_map.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')

def resolve(name,manifest):
    path=current_path(name)
    if path.is_absolute():return path
    base=PRESET if manifest.is_relative_to(PRESET) else PROJECT
    candidates=[base/path,manifest.parent/path]
    return next((p for p in candidates if p.exists()),candidates[0])

def main():
    identity_map()
    manifests=[p for p in PROJECT.rglob('SOURCE_MANIFEST.csv') if 'archive' not in p.relative_to(PROJECT).parts and p!=PROJECT/'SOURCE_MANIFEST.csv' and p!=PRESET/'SOURCE_MANIFEST.csv']
    changed=[]
    for manifest in manifests:
        with manifest.open(newline='') as handle:
            reader=csv.DictReader(handle);fields=reader.fieldnames;rows=list(reader)
        for row in rows:
            row['path']=str(current_path(row['path']))
            target=resolve(row['path'],manifest)
            if not target.is_file():raise AssertionError(f'Missing current inventory source {target}')
            actual=digest(target)
            if actual!=row['sha256']:
                if target.suffix in {'.csv','.gz','.png','.pdf'} and 'current_validation' not in target.parts and target.name!='SOURCE_MANIFEST.csv' and not target.name.startswith('two_part_margins_guide'):
                    raise AssertionError(f'Numeric artifact changed; inventory refresh refused: {target}')
                try:
                    snapshot=execution_source(target,row['sha256'])
                    previous_is_execution_identity=True
                except AssertionError:
                    # A second edit in this same authorized maintenance can change a
                    # live inventory identity which was never used for estimation.
                    # Preserve the pre-task execution source, not a fictitious rerun.
                    before=json.loads((ARCHIVE/'before.json').read_text())['files']
                    original=next((h for name,h in before.items() if current_path(name)==target),None)
                    if original is None or target.suffix not in {'.py','.md','.json'}:
                        raise
                    snapshot=execution_source(target,original)
                    previous_is_execution_identity=False
                changed.append({'manifest':str(manifest),'path':str(target),'old_sha256':row['sha256'],'new_sha256':actual,'execution_identity_snapshot':str(snapshot),'previous_live_hash_is_execution_identity':previous_is_execution_identity,'inventory_refresh_not_estimation':True})
            row['sha256']=actual
        # Record new derived presentation artifacts alongside existing results.
        if manifest.parent.name in {'with_gaps','in_sample_filled'}:
            known={r['path'] for r in rows}
            for p in sorted(manifest.parent.glob('two_part_margins_guide*')):
                name=str(p.relative_to(PROJECT))
                if name not in known:
                    row={k:'' for k in fields};row.update(path=name,sha256=digest(p));rows.append(row)
        with manifest.open('w',newline='') as handle:
            writer=csv.DictWriter(handle,fieldnames=fields);writer.writeheader();writer.writerows(rows)
    out=PROJECT/'report/output/z_freshness_sync';out.mkdir(parents=True,exist_ok=True)
    log=out/'inventory_changes.json'
    previous=json.loads(log.read_text()) if log.exists() else []
    log.write_text(json.dumps(previous+changed,ensure_ascii=False,indent=2)+'\n')
    print({'live_manifests_checked':len(manifests),'updated_identities':len(changed),'execution_records_preserved':True})

if __name__=='__main__':main()
