# Handoff: absolute size by revision sign

Date: 2026-12-02.

`code/run_models.py` now estimates I0, I1 and I2 of `|Y|` on positive revisions (Du=1, 1,681 rows, 421 dates) and negative revisions (Dd=1, 2,717 rows, 565 dates). Same spline ladder, no `vol_z`. Subgroup I3 is not estimated.

On positive revisions `|Y|=Y`. On negative revisions `|Y|=-Y`. The script checks this identity against the signed fit on the same rows and stops if max|diff| exceeds 1e-8. The saved run passes at 0.

Coefficients: `Baseline Regression M2 intensive state/output/results/spline/absolute_direction.csv`. The note sections 7.1 and 7.2 report them in the same I1-versus-I0, I2-versus-I1 order as section 6.

Reading from that file: within positive revisions, I0 Z+ is −100.41 (t −2.68) and I1 state is +10.44 (t 0.46). Within negative revisions, I1 state is +34.22 (t 2.66). Slope interactions are insignificant in both groups.
