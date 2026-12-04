# Module instructions: Extensive C-kink with pooled c

- Read `REGRESSION_SPECIFICATION.md` before changing code or outputs.
- The cleaned parent and the raw C-kink module are read-only inputs.
- The band is the fixing-deviation band in `config/knots.json`. The consensus weight stays 0.4221. Do not multiply them or rebuild the band from cleaned forecasts.
- Analysis sample: `base_sample`, `lbin_ok`, and `cleaned_available`. Outcomes are `Du_clean`, `Dd_clean`, and `Dminus_clean` on the full sample. A direction flip changes the 0/1 label and stays in the equation.
- The level control is `cleaned_prior_log`.
- S0 must match `E_clean_dir_*` within 1e-8 before later specifications are kept.
- Report every pre-specified band. Do not select on p-values.
- Extensive coefficients are not rescaled by 1/(1-c).
