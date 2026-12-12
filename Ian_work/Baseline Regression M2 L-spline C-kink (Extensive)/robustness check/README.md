# Robustness checks

Subfolder of `Baseline Regression M2 L-spline C-kink (Extensive)`.

Implements the two pre-specified checks:

1. **Band-width sensitivity curve**: multipliers 1.0/1.5/1.96/2.58/3.0, S3, negative side primary; report all.
2. **Model-free binned profile**: revision rate by \(|Z|/c(1.96)\) bins, negative side primary.

## Run

```bash
cd "Baseline Regression M2 L-spline C-kink (Extensive)/robustness check"
/usr/local/bin/python3.13 code/run_band_sensitivity.py
/usr/local/bin/python3.13 code/run_binned_profile.py
/usr/local/bin/python3.13 code/make_figures.py
```

Outputs:

- `output/band_sensitivity.csv`
- `output/binned_profile.csv`
- `output/figures/fig_band_sensitivity.png`
- `output/figures/fig_binned_profile.png`

Specification: `ROBUSTNESS_SPECIFICATION.md`. Results: `ROBUSTNESS_RESULTS.md`. All bands/bins are pre-specified; do not select on results.
