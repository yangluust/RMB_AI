# Absolute Revision Size

Status: implemented 2026-11-18.

Conditional intensive-margin models on `D=1`, with the M2 right-hand side.
Outcome: \(|Y|\) in bp, where \(Y=10{,}000[\ln F_t-\ln F_{t-1}]\).

## Models

- **D=1**: \(|Y|\) on all 4,398 revisions.
- **Du=1**: \(|Y|=Y\) on 1,681 upward revisions.
- **Dd=1**: \(|Y|=-Y\) on 2,717 downward revisions.

RHS: `Zcumplus`, `Zcumminus`, eight Lbin dummies (reference 1-10),
`Gplus`, `Gminus`, `prior_log`, `Rplus`, `Rminus`, `Bplus`, `Bminus`, `vol_z`;
FE institution + observation quarter + horizon; date-clustered CR1.

## Two-part decomposition

For a 100bp change in Z:

\[
\frac{\partial E[|Y|]}{\partial Z}
=\beta_P\cdot \overline{|Y|}_{D=1}
+\bar P\cdot \beta_{|Y|},
\]

where \(\beta_P\) is the LPM coefficient for \(P(D=1)\), \(\bar P\) is the
sample revision rate, and \(\beta_{|Y|}\) is the conditional absolute-size
coefficient. The first term is **extensive**, the second **intensive**.

Direction-specific version:

\[
E[|Y|]=P(D^u)E[Y\mid D^u]+P(D^d)E[-Y\mid D^d],
\]

\[
\frac{\partial E[|Y|]}{\partial Z}
=\beta_{Pu}\bar Y_u+\beta_{Pd}\overline{(-Y)}_d
+\bar P_u\beta_{Y|Du}+\bar P_d\beta_{(-Y)|Dd}.
\]

- Probability coefficients are from the M2 Du/Dd models on the base sample
  (232,178 rows); \(P(D)=P(Du)+P(Dd)\).
- The decomposition is a point-estimate descriptive decomposition from linear
  models at sample means; no standard errors, no selection correction.
- The D=1 and Du/Dd decompositions should give the same total; report both as
  a check.

## Sample

- D=1: 4,398 revisions; 762 dates; 79 institutions; 20 quarters.
- Late Lbin bins: 106-147 has 108 revisions, 148+ has 53; report robustness
  with 106+ merged.

## Caveats

- Conditional on revision; selection not modelled.
- Absolute size in bp is not directly comparable to probability coefficients
  in pp; the two-part decomposition is the bridge.
- Late Lbin bins are sparse.
- Conditional associations, not causal effects.
