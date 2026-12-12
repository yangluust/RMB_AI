"""Narrow user-authorized replacement exceptions; never rewrite frozen hash records."""
from pathlib import Path
import hashlib,json

def verify_records(records,project):
    project=Path(project);path=project/'config/centered_c_replacement.json'
    allowed=json.loads(path.read_text())['mutable_roots']
    excluded=[rel for rel in records if any(rel==root or rel.startswith(root+'/') for root in allowed)]
    checked={rel:want for rel,want in records.items() if rel not in set(excluded)}
    bad=[]
    for rel,want in checked.items():
        f=project/rel
        if not f.is_file():bad.append(rel);continue
        with f.open('rb') as stream:got=hashlib.file_digest(stream,'sha256').hexdigest()
        if got!=want:bad.append(rel)
    if bad:raise ValueError('Unapproved source change: '+str(bad[:6]))
    return len(checked)
