# Baseline Regression M2 intensive margin: module instructions

- Read the project AGENTS.md, the M2 specification
  (`Baseline Regression extensive margin/REGRESSION_SPECIFICATION.md`) and
  this module's `REGRESSION_SPECIFICATION.md` first.
- Scope: conditional size models on the revision sample (`D=1`), using the M2
  right-hand side (cumulative Z+ / Z-, Lbin dummies, G+/G-, prior, R+/R-,
  B+/B-, V, institution/quarter/horizon FE).
- Signed Revision and Absolute Revision Size are estimated; see each
  `output/RESULTS.md`. The two-part decomposition at means is non-additive and
  not for inference.
- Sample standard: 2017-01-04 to 2021-12-31, `h <= 252`, valid audited prior,
  cumulative Z available; conditional on `D=1` (4,398 revisions).
- Signed Revision is implemented first. Absolute Revision Size is planned, not
  implemented.
- Do not edit the M1-M4 outputs or the 21-day module. Reuse the base sample
  definition; do not invent a different sample.
