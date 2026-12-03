# Symmetry tests (secondary)

S3, date-clustered CR1. S3 is re-estimated here and checked against `output/results/S3_both/results.json` (max|diff|=0.0e+00).

**No joint test.** The primary secondary test is `sym_within` ($H_0: \beta_1^+=\beta_1^-$). `sym_extra` ($H_0: \beta_2^+=\beta_2^-$) is descriptive only: $X^+>0$ is 481 rows / 21 dates at $k=1.96$.

## Method 1: k = 1.96

| outcome | diff W | se W | p W | p W (Holm) | diff X | se X | p X | X+ rows | X+ dates |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Du | -0.001786 | 0.00201 | 0.3745 | 0.4226 | -0.005558 | 0.03615 | 0.8778 | 481 | 21 |
| Dd | 0.003997 | 0.003198 | 0.2113 | 0.4226 | -0.09166 | 0.04673 | 0.04982 | 481 | 21 |
| Dminus | -0.005783 | 0.003584 | 0.1067 | 0.32 | 0.0861 | 0.06098 | 0.158 | 481 | 21 |

## Method 2: small-k sensitivity (W test)

| k | outcome | diff W | se W | p W | X+ rows | X+ dates |
|---:|---|---:|---:|---:|---:|---:|
| 0.5 | Du | -0.0007229 | 0.003107 | 0.816 | 23869 | 613 |
| 0.5 | Dd | 0.009784 | 0.00496 | 0.04853 | 23869 | 613 |
| 0.5 | Dminus | -0.01051 | 0.005599 | 0.06056 | 23869 | 613 |
| 0.75 | Du | -0.001349 | 0.002458 | 0.5831 | 9679 | 320 |
| 0.75 | Dd | 0.006236 | 0.003748 | 0.09617 | 9679 | 320 |
| 0.75 | Dminus | -0.007586 | 0.004297 | 0.07749 | 9679 | 320 |
| 1 | Du | -0.00193 | 0.002179 | 0.3756 | 4545 | 165 |
| 1 | Dd | 0.005114 | 0.00345 | 0.1382 | 4545 | 165 |
| 1 | Dminus | -0.007044 | 0.003897 | 0.07064 | 4545 | 165 |
| 1.25 | Du | -0.002314 | 0.002035 | 0.2555 | 2044 | 56 |
| 1.25 | Dd | 0.004417 | 0.003373 | 0.1903 | 2044 | 56 |
| 1.25 | Dminus | -0.006731 | 0.003751 | 0.07276 | 2044 | 56 |
| 1.5 | Du | -0.002309 | 0.001975 | 0.2422 | 1299 | 34 |
| 1.5 | Dd | 0.004466 | 0.003366 | 0.1846 | 1299 | 34 |
| 1.5 | Dminus | -0.006775 | 0.003713 | 0.06802 | 1299 | 34 |
| 1.96 | Du | -0.001786 | 0.00201 | 0.3745 | 481 | 21 |
| 1.96 | Dd | 0.003997 | 0.003198 | 0.2113 | 481 | 21 |
| 1.96 | Dminus | -0.005783 | 0.003584 | 0.1067 | 481 | 21 |

## Reading notes

- `sym_within` tests whether within-band slopes are equal across sides.
- `sym_extra` is descriptive: X+ support is too thin at k=1.96 for a confirmatory test.
- Small-k rows are not alternative main specifications: changing k changes the threshold and the estimand. Report all k; do not select on p-values.
- Support/concentration diagnostics (row counts, date counts, top-5-date share of mass) are in `output/results/symmetry_support.csv`.
- If a small-k test rejects symmetry, first check whether it is driven by the few positive-side episodes (2017-09, 2019-07).
