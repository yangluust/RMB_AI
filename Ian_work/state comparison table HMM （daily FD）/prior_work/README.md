# Prior FD-HMM work (transferred)

Original location: `/Users/ianwang/Desktop/lumpy forecast in CNY:USD/ci_analysis/` (legacy workspace).

Copied here on 2026-11-22 for provenance and comparison with the new five-fact state table.

| File | Original role |
|---|---|
| `09_level_deviation.py` | Earlier level-deviation build: HAC mean test, calibrated scan, sup-Wald, 2/3-state HMM on daily FD |
| `10_level_figure.py` | Earlier FD-HMM figure |
| `level_deviation_method.md` | Earlier memo: method, diagnostics, event alignment, limitations |
| `level_hmm.json` | Earlier HMM diagnostics (2-state/3-state, raw/standardized) |
| `hmm_raw_k2_switch_mean_var_p.csv` | Earlier smoothed stress probability, 2-state raw FD HMM |
| `hmm_raw_k3_switch_mean_var_p.csv` | Earlier smoothed stress probability, 3-state raw FD HMM |
| `level_scan.csv` | Earlier calibrated mean-shift scan results |
| `level_change_points.json` | Earlier sup-Wald change-point results |
| `fig_level_deviation.png` | Earlier figure |

The new build (`code/build_fdhmm_comparison.py`) refits the same 2-state raw FD HMM; its smoothed stress probability correlates **1.000** with `hmm_raw_k2_switch_mean_var_p.csv`.

Canonical outputs for the new state comparison are in `output/`; `prior_work/` is kept as the provenance source of the earlier analysis.
