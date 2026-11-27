"""Refresh only the authorized Disagreement module's current file inventory."""
from build_forecast_disagreement import BASE,ROOT,OUTPUT,sha256_file,update_manifest
from pathlib import Path

def main():
    paths=[]
    for folder,role in [('code','code'),('config','config'),('docs','specification'),('tests','test')]:
        for p in (BASE/folder).glob('*'):
            if p.is_file() and p.suffix!='.pyc':paths.append((p,role))
    paths.append((BASE/'README.md','documentation'))
    paths.extend((p,'generated_result') for p in OUTPUT.glob('*') if p.is_file() and p.suffix in ['.csv','.json','.png','.pdf'])
    paths.extend((ROOT/p,'protected_input') for p in ['Replica of Issac‘s 2.5——Prediction influenced by volatility/Consensus Alignment/output/consensus_alignment_panel_h252.csv.gz','Replica of Issac‘s 2.5——Prediction influenced by volatility/Consensus Alignment/output/consensus_alignment_metadata.json'])
    paths.append((ROOT/'docs/forecast_disagreement_fe_handoff.md','handoff'))
    update_manifest(paths)
    print({'current_module_records':len(paths)})

if __name__=='__main__':main()
