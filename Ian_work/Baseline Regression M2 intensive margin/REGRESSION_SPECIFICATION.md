# Baseline Regression M2 intensive margin

Status: Signed Revision and Absolute Revision Size estimated 2026-11-18; see each `output/RESULTS.md`. The two-part decomposition at means is non-additive and not for inference.

## Scope

Conditional size models: among institution-target-day rows where a revision
occurs (`D=1`), how large is the revision, and does the M2 exposure/age block
explain it?

This is the intensive-margin counterpart of M2. It is **conditional on a
revision**; it is not a two-part selection model and not a causal estimate.

## Sample

- Base sample: 2017-01-04 to 2021-12-31, `h <= 252`, valid audited prior,
  cumulative Z available, controls available.
- Estimation sample: `D=1`, i.e. 4,398 revisions (Du=1,681; Dd=2,717).
- Late Lbin bins are thin: 106-147 has 108 revisions, 148+ has 53. Report or
  merge them in size models.

## Right-hand side (same as M2)

\[
Z^{cum}_t=\frac{1}{100}\sum_{\tau\in(\text{reset},t-1]}FD^{bp}_\tau,\quad
Z^{cum+}=\max(Z^{cum},0),\quad Z^{cum-}=\max(-Z^{cum},0).
\]

- Eight Lbin dummies: `1-10` (reference), `11-15`, `16-21`, `22-42`, `43-63`,
  `64-105`, `106-147`, `148+`.
- `G+`, `G-`: split consensus gap (`pre_revision_consensus_gap_log * 100`).
- `prior_log`: log audited prior forecast.
- `R+`, `R-`, `B+`, `B-`: 21-day rolling market/basket log changes, split after
  summing; basket missing days zero-contributed.
- `V`: lagged 20-day volatility, standardized.
- FE: institution + observation quarter + horizon bin.
- Inference: date-clustered CR1, `t(G-1)`; two-way date x institution as
  robustness.

## Models

- `Signed Revision/`: outcome \(Y=10{,}000[\ln F_t-\ln F_{t-1}]\) in bp on
  `D=1`.
- `Absolute Revision Size/`: outcome \(|Y|\) on `D=1`, `Du=1`, `Dd=1` (planned).

## Caveats

- Conditional-on-revision sample; selection is not modelled.
- Coefficients are conditional associations, not causal effects.
- Size in bp is not directly comparable to probability coefficients in pp;
  use a two-part decomposition for economic magnitude.
- The late Lbin bins are sparse; report sensitivity.
