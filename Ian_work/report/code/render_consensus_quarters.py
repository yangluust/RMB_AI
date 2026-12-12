"""Render saved FD20/Trend20 consensus quarterly coefficients without estimation."""
from pathlib import Path
import argparse
from datetime import datetime, timezone
import platform
import sys

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from state_replication import ROOT, digest, draw_consensus_quarter, json_write


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    args = parser.parse_args()
    import json
    config = json.loads(args.config.read_text())
    assert config['indicator'] in ['trend20', 'fd20']
    base = ROOT / config['module_root']
    folder = base / 'Consensus Alignment/output'
    estimation = json.loads((base/'output/results.json').read_text())
    protected = {str(p.relative_to(ROOT)): digest(p) for p in base.rglob('*')
                 if p.is_file() and 'output' in p.parts and
                 (p.suffix in ['.csv', '.gz'] or p.name == 'results.json')}
    inputs, outputs, checks = {}, {}, {}
    for direction in ['upward', 'downward']:
        stem = f'consensus_{direction}_effect'
        path = folder / f'{stem}_across_quarters_h252.csv'
        relative = str(path.relative_to(base))
        assert digest(path) == estimation['output_sha256'][relative], 'Stored estimates changed'
        inputs[str(path.relative_to(ROOT))] = digest(path)
        quarter = pd.read_csv(path)
        fig = draw_consensus_quarter(quarter=quarter,
            title=f'Consensus Alignment: {direction.title()}',
            ylabel='Probability change per 100 bp signed consensus gap',
            folder=folder, stem=stem, config=config)
        assert len(fig.axes) == 1, 'Quarterly plot must have only the gap axis'
        ax = fig.axes[0]
        assert len(ax.lines) == 2, 'Only coefficient and zero reference lines'
        np.testing.assert_array_equal(ax.lines[0].get_ydata(), quarter.beta)
        assert len(ax.collections) == 1
        vertices = ax.collections[0].get_paths()[0].vertices
        for index, row in enumerate(quarter.itertuples()):
            bounds = vertices[vertices[:, 0] == index, 1]
            np.testing.assert_allclose([bounds.min(), bounds.max()],
                                       [row.ci95_lower, row.ci95_upper])
        assert not any('Corr' in text.get_text() for text in ax.texts)
        checks[direction] = {'single_gap_axis': True, 'coefficient_values_identical': True,
                             'ci_bounds_identical': True, 'state_overlay_removed': True,
                             'correlation_annotation_removed': True}
        plt.close(fig)
        for ext in ['png', 'pdf']:
            output = folder/f'{stem}_across_quarters_h252.{ext}'
            outputs[str(output.relative_to(ROOT))] = digest(output)
    assert all(digest(ROOT/p) == h for p, h in protected.items())
    json_write(base/'output/consensus_quarter_presentation.json', {
        'generated_at_utc': datetime.now(timezone.utc).isoformat(),
        'presentation': 'gap coefficient and 95% CI only; no state overlay, right axis or correlation annotation',
        'estimation_run': False, 'numerical_assets_unchanged': True,
        'protected_numerical_files': len(protected), 'validation': checks,
        'input_sha256': inputs, 'output_sha256': outputs,
        'estimation_record': 'output/results.json',
        'identity_policy': 'This presentation record supersedes only the four quarterly figure hashes in the original estimation record.',
        'code_sha256': {str(p.relative_to(ROOT)): digest(p) for p in
                        [Path(__file__).resolve(), ROOT/'report/code/state_replication.py']},
        'command': sys.argv,
        'runtime': {'python': platform.python_version(), 'executable': sys.executable,
                    'matplotlib': matplotlib.__version__, 'pandas': pd.__version__}})
    print({'indicator': config['indicator_label'], 'quarterly_figures_updated': 2,
           'png_and_pdf': True, 'numerical_assets_unchanged': True})


if __name__ == '__main__':
    main()
