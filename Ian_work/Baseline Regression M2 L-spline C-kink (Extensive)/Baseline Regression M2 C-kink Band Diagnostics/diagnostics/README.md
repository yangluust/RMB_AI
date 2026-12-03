# Diagnostics behind §2–§4 and the 24.6% support claim

This folder makes the descriptive/coverage numbers in the C-kink logic-flow note traceable inside the Nov-2026 workspace.

## Files

- `code/01_diagnostics.py` — adapted from `ci_analysis/01_diagnostics.py`. It reads only data under the Nov-2026 project and writes the outputs below. Run from this `diagnostics/` folder.
- `output/diagnostics.json` — daily FD moments, ACF, LRV multipliers by Bartlett bandwidth, regime/year means, and the five iid tests used in §3.3: Ljung–Box (levels), Ljung–Box (squared), ARCH–LM, runs, and first-half vs second-half KS. It also stores both the conventional iid t for the mean (`mean_naive_t`, about −3.9) and the Newey–West t (`mean_over_nw_se_t`, about −2.07). Supports the ACF(1)=0.307, LRV multiplier 3.53, skewness, kurtosis, mean −0.696 bp/day, and the five-test rejection sentence.
- `output/band_calibration.csv` — coverage at the row level under iid, iid+drift, LRV, LRV+drift and EWMA-vol nulls. Supports the 80.8% iid coverage, the 93.8% symmetric LRV coverage, and the 264 outside revisions.
- `output/by_lbin.csv` and `output/z_by_lbin.csv` — coverage and moments by duration bin.
- `symmetry_support.csv` — copied from `Baseline Regression M2 L-spline C-kink (Extensive)/output/results/symmetry_support.csv`. It contains row/date support and the top-5-date share of X+ mass; at k=1 the top five dates account for 24.6% of X+ mass.

## Reproduce

```bash
cd "Baseline Regression M2 L-spline C-kink (Extensive)/Baseline Regression M2 C-kink Band Diagnostics/diagnostics"
/usr/local/bin/python3.13 code/01_diagnostics.py
```

The script writes to `diagnostics/output/` and does not modify any other project folder.
