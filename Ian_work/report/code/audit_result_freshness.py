"""Check direct and transitive result dependencies with explicit history scope."""
import hashlib
import json
from pathlib import Path
import re
from artifact_identity import current_path

PROJECT = Path(__file__).resolve().parents[2]
PRESET = PROJECT / '(preset)Cumulative Fixing Deviation between two adjustments'
EXTERNAL = PROJECT.parent / (PROJECT.name + ' availability audit')
HEX = re.compile(r'^[0-9a-f]{64}$')

def digest(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()

def recorded_inputs(value):
    """Extract named path/hash pairs and recursively keyed path/hash records."""
    found = {}
    if isinstance(value, dict):
        paths, hashes = value.get('input_paths', {}), value.get('input_sha256', {})
        if isinstance(paths, dict) and isinstance(hashes, dict):
            found.update({p:hashes[k] for k,p in paths.items()
                          if isinstance(p,str) and k in hashes and isinstance(hashes[k],str) and HEX.fullmatch(hashes[k])})
        if isinstance(value.get('path'),str) and isinstance(value.get('sha256'),str):
            found[value['path']] = value['sha256']
        config = value.get('effective_config', {})
        if isinstance(config,dict) and isinstance(config.get('input'),str) and isinstance(value.get('input_sha256'),str):
            found[config['input']] = value['input_sha256']
        for key,nested in value.items():
            if isinstance(nested,str) and HEX.fullmatch(nested) and ('/' in key or Path(key).suffix in {'.json','.csv','.gz','.py','.md'}):
                found[key] = nested
            elif isinstance(nested,(dict,list)):
                found.update(recorded_inputs(nested))
    elif isinstance(value,list):
        for nested in value:
            found.update(recorded_inputs(nested))
    return found

def resolve(name, metadata):
    path = current_path(name)
    if path.is_absolute():
        return path
    candidates = [PROJECT/path, PRESET/path, EXTERNAL/path, metadata.parent/path]
    return next((p for p in candidates if p.is_file()), candidates[0])

def history(path):
    if 'archive' in path.parts:
        return True
    if path.is_relative_to(EXTERNAL/'output/remaining_work/authorized_estimation'):
        return 'consensus_alignment' not in path.parts
    if path.is_relative_to(PROJECT/'Baseline Regression') or path.is_relative_to(PROJECT/'Two-Part Process Validation'):
        return path.parent.name in {'output','volatility_x'} and not any(v in path.parts for v in ['with_gaps','in_sample_filled','fd_version_reruns'])
    return False

def transitive_closure(graph, seeds):
    affected = set(seeds)
    while True:
        new = {node for node,links in graph.items() if any(link in affected for link in links)}
        if new <= affected:
            return affected
        affected.update(new)

def projection_proof_current():
    import pandas as pd
    proof=json.loads((EXTERNAL/'output/fd_freshness_sync/forecast_accuracy_projection_validation.json').read_text())
    if not all(proof['validation'].values()) or digest(Path(proof['comparison_code']))!=proof['comparison_code_sha256']:
        return False
    if not all(digest(Path(p))==h for p,h in proof['protected_comparison_files'].items()):
        return False
    for row in proof['checks']:
        frame=pd.read_csv(row['input_path'],usecols=row['consumed_columns']).sort_values(row['key']).reset_index(drop=True)
        identity=hashlib.sha256(frame.to_csv(index=False,float_format='%.17g').encode()).hexdigest()
        if identity!=row['projection_sha256']:
            return False
    return True

def dependency_rows():
    folders = [PRESET/'output/zfd_distribution',PROJECT/'Baseline Regression',PROJECT/'Two-Part Process Validation',PROJECT/'report/output',EXTERNAL/'output']
    nodes = set()
    for folder in folders:
        nodes.update(p for p in folder.rglob('*.json') if p.name.endswith('metadata.json') or p.name in {'diagnostics.json','run_record.json'})
    nodes = {p for p in nodes if 'archive' not in p.parts and not p.is_relative_to(PROJECT/'report/output/z_freshness_sync')}
    seeds = {PRESET/name for name in ['data/market_residual_fixing_deviation_regime_selected_30d.csv','data/market_residual_fixing_deviation_regime_selected_30d_diagnostics.json','output/strict_cumulative_fixing_deviation_panel_h252.csv.gz','output/strict_revision_sample_h252.csv.gz','output/strict_sample_diagnostics.json','config/strict_pipeline.json','output/in_sample_filled/daily_residuals.csv','output/in_sample_filled/cumulative_fixing_deviation_panel_h252.csv.gz','output/in_sample_filled/revision_sample_h252.csv.gz','output/in_sample_filled/diagnostics.json','output/in_sample_filled/transition_status.csv']}
    # Forecast Accuracy uses audit keys and target/horizon masks, not FD values.
    # Its numerical outputs are protected and rebuilt masks were verified equal.
    independent = {p for p in nodes if p.is_relative_to(EXTERNAL/'output/forecast_accuracy_sample_comparison')}
    edges,graph = {},{}
    for node in sorted(nodes):
        edges[node] = {resolve(k,node):h for k,h in recorded_inputs(json.loads(node.read_text())).items()}
        graph[node] = set(edges[node]) if node not in independent else set()
        for file in edges[node]:
            producers = [p for p in nodes if p.parent == file.parent and p != file and p.name in {'diagnostics.json','metadata.json','availability_audit_metadata.json'}]
            if file.suffix in {'.csv','.gz'} and producers:
                graph.setdefault(file,set()).update(producers)
    affected = transitive_closure(graph,seeds)
    rows=[];cache={};projection_valid=None
    for node in sorted(nodes):
        for source,recorded in edges[node].items():
            if source not in affected:
                continue
            if source not in cache:
                cache[source] = digest(source) if source.is_file() else None
            current=cache[source]
            status='current' if recorded==current else ('historical_input_mismatch' if history(node) else 'stale_current_input')
            if node in independent and recorded!=current:
                if projection_valid is None:
                    projection_valid=projection_proof_current()
                if projection_valid:
                    status='fd_independent_projection_verified'
            if current is None:status='missing_source'
            rows.append({'metadata_path':str(node),'input_path':str(source),'recorded_sha256':recorded,'current_sha256':current,'status':status,'scope':'retained_history' if history(node) else 'current','dependency_depth':'direct_fd' if source in seeds else 'transitive_result'})
    return rows
