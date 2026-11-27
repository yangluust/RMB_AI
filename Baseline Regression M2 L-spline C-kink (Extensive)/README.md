# Baseline Regression M2 L-spline C-kink (Extensive)

**Origin:** `Baseline Regression extensive margin/M2 Cumulative Z plus L`.
This module extends the extensive-margin M2 with:
1. a natural cubic spline baseline in the spell length `L` (instead of Lbin dummies);
2. a kink in cumulative FD `C` at the 1.96·σ_LR·√m noise band (instead of a single linear slope).

S0 is an exact M2 replication and serves as the validation gate. The module does not replace M2.

## Structure

```text
REGRESSION_SPECIFICATION.md   # full design, hypotheses, pre-specified choices
config/knots.json             # sigma/LRV, knot multipliers, spline knots
config/specs.json             # S0-S4, outcomes, FE/controls, validation
code/build_regressors.py      # builds L-spline basis, kink W/X, audits
output/regressors/            # parent with regressors + audit files
REGRESSION_SPECIFICATION.md   # see §8 for future run/verify/figure files
```

## Run

```bash
cd "Baseline Regression M2 L-spline C-kink (Extensive)"
/usr/local/bin/python3.13 code/build_regressors.py
```

The builder reads the M2 parent (read-only), adds regressors, and writes:
- `output/regressors/parent_with_regressors.csv.gz`
- `output/regressors/regressor_audit.json`
- `output/regressors/kink_by_lbin.csv`
- `output/regressors/spline_basis_audit.csv`

Models S0-S3 are estimated; see `RESULTS.md`. S0 reproduces M2 exactly (max coefficient difference 0). Note: `X+ > 0` is only 0.21% of the analysis sample (481 rows), while `X- > 0` is 5.98% (13,895 rows); positive-side kink estimates are appendix/descriptive only. `verify_models.py` is still to be written.

## Robustness checks

`robustness check/` contains the pre-specified band-width sensitivity and model-free binned profile. **Result: they do not justify a unique 1.96 threshold**; see `robustness check/ROBUSTNESS_RESULTS.md`. The beyond-band sign is robust, but the sharp-kink/two-state claim is not.

## Key definitions

- `Z = Zcum` in 100 bp units; `m = L − 1`.
- `c = 1.96 * (σ_LR / 100) * sqrt(m)`, σ_LR = 11.6955 bp (daily FD LRV scale).
- `W+ = min(Z+, c)`, `X+ = max(Z+ − c, 0)`; analogous for negative side.
- Spline: natural cubic in `L`, internal knots 10/30/70/150; fixed, not data-driven; 5 spline columns (6 raw columns minus one redundant with the intercept).

## Status

- Specification: written.
- Regressor builder: implemented and to be run/validated.
- Models: S0-S4 estimated; S0 validation PASS (max diff 0). S4 finds no rejection of L-invariance (negative side, coarse groups). `RESULTS.md` has the findings.
