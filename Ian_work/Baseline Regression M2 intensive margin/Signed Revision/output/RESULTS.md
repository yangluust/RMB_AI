# Signed Revision: first results

Date: 2026-11-20. Sample: D=1 from the M2 base sample.

## Sample

| Item | Value |
|---|---:|
| Revisions (D=1) | 4,398 |
| Upward / downward | 1,681 / 2,717 |
| Dates | 762 |
| Institutions | 79 |
| Quarters | 20 |
| Horizon bins | 12 |
| First / last revision date | 2017-01-12 / 2021-12-28 |
| Y mean / SD | -32.6 bp / 286.4 bp |

Late Lbin bins are sparse: 106-147 has 108 revisions, 148+ has 53.

## Main signed-size result

Outcome: \(Y=10{,}000[\ln F_t-\ln F_{t-1}]\) in bp, conditional on D=1.
RHS: Zcum+/Zcum-, Lbin dummies (ref 1-10), G+/G-, prior, R+/R-, B+/B-, V;
FE institution + quarter + horizon; date-clustered CR1.

| Term | Coefficient (bp) | t |
|---|---:|---:|
| Zcum+ | **-49.08** | **-2.02** |
| Zcum- | **+18.88** | **2.20** |

- N = 4,398; dates = 762; original R² = 0.693; within R² = 0.633.
- Robustness: two-way cluster (-49.08, t=-2.20; +18.88, t=1.94), merged
  106+ (-49.77, -2.04; +17.53, 2.03), 1%/99% winsor (-53.16, -2.29; +17.22,
  2.72), Z×V interactions (-50.74, -2.12; +19.22, 2.30).
- Target FE attenuates: (-44.36, t=-1.81; +13.64, t=1.57).

## But this is not a clean intensive-margin effect

Direction-specific checks:

| Model | N | Z+ | t | Z- | t |
|---|---:|---:|---:|---:|---:|
| Signed, D=1 | 4,398 | -49.08 | -2.02 | +18.88 | 2.20 |
| Signed, Du=1 | 1,681 | -74.10 | -1.97 | +18.41 | 1.44 |
| Signed, Dd=1 | 2,717 | -25.74 | -1.11 | +8.53 | 1.00 |
| Absolute, D=1 | 4,398 | +5.73 | 0.25 | +11.89 | 1.43 |
| Absolute, Du=1 | 1,681 | -74.10 | -1.97 | +18.41 | 1.44 |
| Absolute, Dd=1 | 2,717 | +25.74 | 1.11 | -8.53 | -1.00 |

**Absolute size on D=1 is insignificant** (Z+ +5.73 bp, t=0.25; Z- +11.89 bp,
t=1.43). The significant signed-D=1 result is therefore not a robust
"larger revisions" effect; it partly reflects the **direction composition**
(more downward vs upward revisions) and a marginal within-Du intensity effect
(Z+ -74.10 bp, t=-1.97).

## Fit

- Original R² = 0.6928; within R² = 0.633.
- Controls alone (no Z, no Lbin): R² = 0.6895.
- Lbin + controls: 0.6905; Z + controls: 0.6913; full: 0.6928.
- The high R² is driven by FE/controls, not by Z; Z adds about 0.003 in R².

## Interpretation

1. At first glance, signed size responds to cumulative FD in the convergence
   direction: positive FD (RMB weak) makes revisions more negative; negative FD
   (RMB strong) makes them more positive.
2. But the absolute-size models are null, and the direction-specific signed
   models are weak. The signed-D=1 coefficient should **not** be reported as
   proof of an intensive-margin effect.
3. This is consistent with the advisor's caution that the information effect is
   mainly extensive; our signed result is likely composition/within-Du, not a
   broad size response.
4. Conditional sample; no selection correction; late Lbin bins sparse.

## Next

- Absolute Revision Size: |Y| on D=1, Du=1, Dd=1 (planned module subfolder).
- Two-part decomposition: \(E[Y|Z]=P(D=1|Z)E[Y|D=1,Z]\) to separate extensive
  and intensive contributions.
- Do not use the signed-D=1 coefficient as the headline without the
  direction-specific checks.

## Files

- `../output/signed_revision_sample.csv.gz`
- `../output/coverage.json`
- `output/results.json`
- `output/coefficients.csv`
- `output/direction_checks.csv`
- `code/build_sample.py`, `code/run.py`, `code/check_direction.py`
