# Baseline Regression M2 L-spline C-kink (Extensive + Pooled C)

Status: specification written 2026-12-02. This module repeats the executed
extensive-margin L-spline / C-kink flow on consensus-weight-adjusted forecasts.
It does not replace the raw-forecast kink module or the cleaned linear M2 module.

Origin of the regression menu: `Baseline Regression M2 L-spline C-kink (Extensive)`.
Origin of the cleaned forecast: `Baseline Regression cleaned M2 (pooled c)`.

## 1. What changes, and what stays

The noise band is a property of daily fixing deviation. It is not rebuilt from
the cleaned forecast. With Z in 100 bp units and m = L − 1,

\[
c_{band}=1.96\cdot\frac{\hat\sigma_{LR}}{100}\cdot\sqrt{m}=0.229232\sqrt{m},
\]

using the stored daily-FD moments \(\hat\sigma_{LR}=11.69550765678913\) bp.
The builder recomputes those moments and stops if they differ from
`config/knots.json`.

The consensus weight is a different parameter, fixed at \(c=0.4221\):

\[
b=\frac{f-cF}{1-c}.
\]

It enters only through the already constructed cleaned parent:

- outcome direction uses the sign of the cleaned revision;
- the lagged level control is `cleaned_prior_log`;
- rows without a cleaned prior are outside the analysis sample.

Extensive coefficients are probabilities. They are not rescaled by \(1/(1-c)\).

## 2. Sample and outcomes

Parent, read-only: `Baseline Regression cleaned M2 (pooled c)/output/cleaned_m2_parent.csv.gz`.

Analysis sample: `base_sample`, `lbin_ok`, and `cleaned_available`. On the
current parent this is 231,446 rows. Every M2 base row has `lbin_ok`, so the
rule matches the cleaned extensive sample used by `E_clean_dir_*`.

Grain/key: `date × company × target_id`.

Full-sample linear probability. A row that changes direction stays in the
same equation and changes labels:

\[
D^{u,clean}=\mathbf 1\{Y^{clean}>0\},\quad
D^{d,clean}=\mathbf 1\{Y^{clean}<0\},\quad
D^{-,clean}=D^{u,clean}-D^{d,clean}.
\]

A raw upward revision that becomes a cleaned downward revision has
\(D^{d,clean}=1\) and \(D^{u,clean}=0\). Inaction stays zero on both
indicators, because the cleaned level is held and the cleaned revision is
exactly zero. Exactly-zero cleaned revisions at a raw revision are excluded
from both direction indicators; the cleaned parent has none. Rows without a
cleaned prior or cleaned revision are dropped, not imputed.

FE: `company`, `decision_quarter`, `horizon_bin`.
Controls: `Gplus`, `Gminus`, `cleaned_prior_log`, `Rplus`, `Rminus`, `Bplus`, `Bminus`, `vol_z`.
Inference: date-clustered CR1, \(t(G-1)\).

## 3. Regressors

\[
W^+=\min(Z^+,c_{band}),\quad X^+=\max(Z^+-c_{band},0),
\]

and the same split for the negative side. Identities \(W+X=Z\) are validation
gates. The duration baseline is the same natural cubic spline in L, internal
knots 10/30/70/150, five stored columns. L = 1 has a zero band and does not
contribute a kink slope.

## 4. Specifications

| Spec | Duration control | Cumulative FD | Role |
|---|---|---|---|
| S0 | eight Lbin dummies, reference 1–10 | linear \(Z^+,Z^-\) | replicate `E_clean_dir_*` |
| S1 | spline in L | linear \(Z^+,Z^-\) | duration-control check |
| S2 | Lbin dummies | kink \(W,X\) | kink with the M2 duration controls |
| S3 | spline in L | kink \(W,X\) | main specification |
| S4 | spline in L plus coarse group dummies | negative-side kink × groups 1–15 / 16–42 / 43–105 / 106+ | exploratory L-invariance |

S0 must match the full saved coefficient vector of
`E_clean_dir_Du_clean`, `E_clean_dir_Dd_clean`, and
`E_clean_dir_Dminus_clean` within \(10^{-8}\). A failure stops S1–S4.

Primary kink tests, negative side: \(\beta_1^-=0\), \(\beta_2^-=0\), and
\(\beta_1^-=\beta_2^-\). Positive-side coefficients are reported and read as
descriptive. The same executed robustness menu is repeated: band multipliers
1.0, 1.5, 1.96, 2.58, 3.0; the model-free binned profile of \(|Z|/c_{band}\);
within-band symmetry \(H_0:\beta_1^+=\beta_1^-\) with Holm adjustment across
the three outcomes; and the small-k symmetry grid 0.50, 0.75, 1.00, 1.25,
1.50, 1.96. All values of k are reported. Changing k changes the estimand.

The source module listed spline-knot sensitivity and two-way clustering in
its specification, and did not estimate them. This module follows that
executed menu.

## 5. Reading rule

A threshold claim requires \(\beta_1\) near zero, \(\beta_2>0\), and rejection
of \(\beta_1=\beta_2\). S0 is the linear cleaned benchmark. This module does
not replace that benchmark, and it does not propagate uncertainty from the
first-stage consensus weight.

## 6. Layout

```text
config/specs.json
config/knots.json
config/symmetry_tests.json
code/build_regressors.py
code/run_models.py
code/run_s4_l_invariance.py
code/run_symmetry_tests.py
code/make_figures.py
code/make_s4_figure.py
code/write_results.py
code/run_all.py
robustness check/
output/
```

Entry command, from the project root:

```bash
/usr/local/bin/python3.13 "Baseline Regression M2 L-spline C-kink (Extensive+Pooled C)/code/run_all.py"
```
