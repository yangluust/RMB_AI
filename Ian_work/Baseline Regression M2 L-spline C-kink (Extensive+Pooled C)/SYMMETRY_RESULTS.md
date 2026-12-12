# Symmetry tests (secondary)

S3 on cleaned directions, date-clustered CR1. Re-estimated against `output/results/S3_both/results.json` (max|diff|=0.0e+00).

At k=1.96, X+ > 0 has 470 rows and 21 dates. `sym_extra` is descriptive. `sym_within` is the secondary test, with Holm adjustment across the three outcomes.

## k = 1.96

| outcome | diff W | se W | p W | p W (Holm) | diff X | se X | p X | X+ rows | X+ dates |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Du_clean | -0.0007359 | 0.002197 | 0.7377 | 0.7424 | 0.02547 | 0.05414 | 0.6381 | 470 | 21 |
| Dd_clean | 0.003413 | 0.003134 | 0.276 | 0.7424 | -0.1226 | 0.02906 | 2.434e-05 | 470 | 21 |
| Dminus_clean | -0.004149 | 0.003588 | 0.2475 | 0.7424 | 0.1481 | 0.06567 | 0.02412 | 470 | 21 |

## Small-k sensitivity (within-band test)

| k | outcome | diff W | se W | p W | X+ rows | X+ dates |
|---:|---|---:|---:|---:|---:|---:|
| 0.5 | Du_clean | 0.0004692 | 0.003299 | 0.8869 | 23802 | 613 |
| 0.5 | Dd_clean | 0.009367 | 0.004741 | 0.04817 | 23802 | 613 |
| 0.5 | Dminus_clean | -0.008897 | 0.005357 | 0.09673 | 23802 | 613 |
| 0.75 | Du_clean | -0.0001492 | 0.002644 | 0.955 | 9640 | 320 |
| 0.75 | Dd_clean | 0.005689 | 0.003631 | 0.1171 | 9640 | 320 |
| 0.75 | Dminus_clean | -0.005838 | 0.00422 | 0.1665 | 9640 | 320 |
| 1 | Du_clean | -0.0008477 | 0.002385 | 0.7223 | 4519 | 165 |
| 1 | Dd_clean | 0.004593 | 0.003358 | 0.1714 | 4519 | 165 |
| 1 | Dminus_clean | -0.00544 | 0.003884 | 0.1613 | 4519 | 165 |
| 1.25 | Du_clean | -0.001414 | 0.002237 | 0.5275 | 2025 | 55 |
| 1.25 | Dd_clean | 0.004026 | 0.003289 | 0.2209 | 2025 | 55 |
| 1.25 | Dminus_clean | -0.00544 | 0.003739 | 0.1457 | 2025 | 55 |
| 1.5 | Du_clean | -0.001434 | 0.002176 | 0.5099 | 1285 | 34 |
| 1.5 | Dd_clean | 0.004056 | 0.003283 | 0.2166 | 1285 | 34 |
| 1.5 | Dminus_clean | -0.00549 | 0.003698 | 0.1377 | 1285 | 34 |
| 1.96 | Du_clean | -0.0007359 | 0.002197 | 0.7377 | 470 | 21 |
| 1.96 | Dd_clean | 0.003413 | 0.003134 | 0.276 | 470 | 21 |
| 1.96 | Dminus_clean | -0.004149 | 0.003588 | 0.2475 | 470 | 21 |

Changing k changes the band and the estimand. All k are reported.

