# Absolute Revision Size: results

Date: 2026-11-20. Sample: D=1 from the M2 base sample; M2 extensive and intensive RHS include controls.

## Sample

| Item | Value |
|---|---:|
| Revisions (D=1) | 4,398 |
| Upward / downward | 1,681 / 2,717 |
| Dates | 762 |
| Institutions | 79 |
| Quarters | 20 |
| Horizon bins | 12 |

## Absolute-size models

Outcome: \(|Y|\) in bp. RHS and FE are the M2 specification.

| Model | N | Z+ (bp) | t | Z- (bp) | t | R² |
|---|---:|---:|---:|---:|---:|---:|
| Absolute, D=1 | 4,398 | +5.73 | 0.25 | +11.89 | 1.43 | 0.445 |
| Absolute, Du=1 | 1,681 | **-74.10** | **-1.97** | +18.41 | 1.44 | 0.579 |
| Absolute, Dd=1 | 2,717 | +25.74 | 1.11 | -8.53 | -1.00 | 0.532 |

**Absolute size on D=1 is null.** The only marginal coefficient is the Du=1
Z+ effect (-74.10 bp, t=-1.97); Dd=1 is null. This is the opposite of a broad
"revisions get larger" story.

Robustness for D=1:

| Spec | Z+ | t | Z- | t |
|---|---:|---:|---:|---:|
| Main | +5.73 | 0.25 | +11.89 | 1.43 |
| Two-way cluster | +5.73 | 0.25 | +11.89 | 1.52 |
| 1%/99% winsor | +3.70 | 0.17 | +7.91 | 1.23 |
| 106+ merged | +6.37 | 0.28 | +13.14 | 1.60 |
| Target FE | +1.36 | 0.06 | +12.51 | 1.47 |

All null.

## Total (unconditional) absolute-size check

A direct regression of \(|Y|\) on the **base sample** (zeros for inaction,
same RHS/FE) gives:

- Z+ = +1.022 bp (t=0.99)
- Z- = +0.664 bp (t=2.27)

This is the **total** effect on expected absolute revision. The conditional
D=1 models are null; the difference is consistent with an extensive-margin
channel, not a conditional-size channel.

## Two-part decomposition: attempted, not usable as reported

The simple at-means decomposition

\[
\frac{\partial E[|Y|]}{\partial Z}
=\beta_P\,\overline{|Y|}_{D=1}+\bar P\,\beta_{|Y|}
\]

and its Du/Dd version **do not give the same total**:

| Sign | D decomposition total | Du/Dd decomposition total |
|---|---:|---:|
| Z+ | 0.896 bp | 0.494 bp |
| Z- | 0.558 bp | 0.400 bp |

The D version ignores the change in the Du/Dd mix; the Du/Dd version evaluated
at raw means ignores the covariance between Z and FE/controls. The
decomposition is therefore **non-additive** and not suitable for inference.
`two_part.csv` is a diagnostic only; do not report its shares.

A correct version would need counterfactual predictions that keep the
FE/control composition fixed, not product-of-means arithmetic. That is a
separate implementation task.

## Interpretation

1. **No robust conditional size effect.** Absolute D=1 is null; Du is marginal
   and Dd is null. The signed-D=1 significance from the previous step is
   composition/direction, not magnitude.
2. The unconditional absolute-size Z- coefficient is significant, but since the
   conditional size models are null, it is most consistent with the extensive
   margin (more revisions), not larger revisions.
3. This supports the advisor's conclusion that the information effect is
   extensive-margin driven in this setting.
4. Conditional sample; no selection correction; late Lbin bins sparse.

## Files

- `output/results.json`
- `output/coefficients.csv`
- `output/two_part.csv` (diagnostic only)
- `code/run.py`
