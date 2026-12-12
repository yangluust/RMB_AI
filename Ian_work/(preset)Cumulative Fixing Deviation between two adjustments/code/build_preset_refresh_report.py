"""Validate saved preset completion evidence and show maintained report entries."""
from __future__ import annotations
import json
from profile_zfd_distribution import ROOT


def main():
    out = ROOT / 'output/preset_refresh'
    run = json.loads((out/'run_record.json').read_text())
    validation = json.loads((ROOT/'output/current_validation/validation_record.json').read_text())
    independent = json.loads((out/'independent_distribution_validation.json').read_text())
    if not (run['protected_files_unchanged'] and run['contract_checks']['passed'] and independent['passed']):
        raise ValueError('Completion entry requires successful saved validation')
    if validation['unique_intervals_directly_checked'] <= 0:
        raise ValueError('Missing saved strict-interval validation')
    for path in [ROOT.parent/'docs/z_freshness_sync_handoff.md', ROOT/'output/zfd_distribution/results_CN.md', out/'run_record.json']:
        if not path.is_file():
            raise FileNotFoundError(path)
        print(path)


if __name__=='__main__':main()
