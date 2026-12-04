# Module instructions: Baseline Regression M2 L-spline C-kink (Extensive)

- Read `REGRESSION_SPECIFICATION.md`, `config/specs.json`, and `config/knots.json` before changing code or outputs.
- The M2 parent (`Baseline Regression extensive margin/output/parent_diagnostics.csv.gz`) is read-only; do not modify the extensive-margin module.
- Do not change the analysis sample (`base_sample == True and lbin_ok == True`); S0 must reproduce M2 exactly.
- Pre-specified choices: knot 1.96 (sensitivities 1.5/2.0/2.58); spline knots 10/30/70/150; outcomes Du/Dd/Dminus. Do not tune on results.
- Every model build must run the independent verifier and record input/code/output hashes.
- No causal language; `L` is endogenous spell duration and the kink is imposed.
