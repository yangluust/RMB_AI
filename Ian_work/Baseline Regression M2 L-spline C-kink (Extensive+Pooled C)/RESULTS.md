# Cleaned-direction L-spline C-kink: results

Generated from `output/results` and `robustness check/output`.
Consensus weight 0.4221. The noise band is the fixing-deviation band.
Extensive coefficients are probabilities and are not rescaled by 1/(1-c).

## Sample

| Item | N |
|---|---:|
| Analysis rows | 231,446 |
| Fixing dates | 1,216 |
| Raw revisions in the analysis sample | 4,386 |
| Cleaned up / cleaned down | 1,746 / 2,640 |
| Raw up / raw down in this sample | 1,676 / 2,710 |
| Direction changes | 260 |
| Raw up to cleaned down | 95 |
| Raw down to cleaned up | 165 |

S0 matches `E_clean_dir_*` with maximum absolute coefficient difference 2.442e-15. Validation passed: True.

## Key coefficients

| Spec | Outcome | Term | Estimate | t | p |
|---|---|---|---:|---:|---:|
| S0_cleaned_replication | Du_clean | Zcumplus | 0.000564 | 0.27 | 0.7910 |
| S0_cleaned_replication | Du_clean | Zcumminus | 0.000884 | 1.62 | 0.1051 |
| S0_cleaned_replication | Dd_clean | Zcumplus | 0.003448 | 1.14 | 0.2526 |
| S0_cleaned_replication | Dd_clean | Zcumminus | 0.000532 | 0.89 | 0.3714 |
| S0_cleaned_replication | Dminus_clean | Zcumplus | -0.002884 | -0.83 | 0.4071 |
| S0_cleaned_replication | Dminus_clean | Zcumminus | 0.000353 | 0.47 | 0.6358 |
| S1_lspline_only | Du_clean | Zcumplus | 0.000166 | 0.08 | 0.9384 |
| S1_lspline_only | Du_clean | Zcumminus | 0.000915 | 1.44 | 0.1506 |
| S1_lspline_only | Dd_clean | Zcumplus | 0.002722 | 0.89 | 0.3714 |
| S1_lspline_only | Dd_clean | Zcumminus | 0.000170 | 0.26 | 0.7968 |
| S1_lspline_only | Dminus_clean | Zcumplus | -0.002556 | -0.73 | 0.4648 |
| S1_lspline_only | Dminus_clean | Zcumminus | 0.000744 | 0.88 | 0.3794 |
| S2_kinkC_only | Du_clean | Wplus | -0.000008 | -0.00 | 0.9973 |
| S2_kinkC_only | Du_clean | Xplus | 0.025870 | 0.46 | 0.6439 |
| S2_kinkC_only | Du_clean | Wminus | 0.000318 | 0.31 | 0.7534 |
| S2_kinkC_only | Du_clean | Xminus | 0.001821 | 1.06 | 0.2874 |
| S2_kinkC_only | Dd_clean | Wplus | 0.003747 | 1.14 | 0.2533 |
| S2_kinkC_only | Dd_clean | Xplus | -0.124582 | -4.46 | 0.0000 |
| S2_kinkC_only | Dd_clean | Wminus | 0.000040 | 0.03 | 0.9736 |
| S2_kinkC_only | Dd_clean | Xminus | 0.001434 | 0.96 | 0.3380 |
| S2_kinkC_only | Dminus_clean | Wplus | -0.003755 | -1.00 | 0.3169 |
| S2_kinkC_only | Dminus_clean | Xplus | 0.150452 | 2.30 | 0.0218 |
| S2_kinkC_only | Dminus_clean | Wminus | 0.000278 | 0.19 | 0.8519 |
| S2_kinkC_only | Dminus_clean | Xminus | 0.000387 | 0.18 | 0.8571 |
| S3_both | Du_clean | Wplus | -0.000521 | -0.23 | 0.8211 |
| S3_both | Du_clean | Xplus | 0.027428 | 0.51 | 0.6117 |
| S3_both | Du_clean | Wminus | 0.000215 | 0.19 | 0.8521 |
| S3_both | Du_clean | Xminus | 0.001963 | 1.15 | 0.2522 |
| S3_both | Dd_clean | Wplus | 0.002654 | 0.79 | 0.4291 |
| S3_both | Dd_clean | Xplus | -0.120979 | -4.15 | 0.0000 |
| S3_both | Dd_clean | Wminus | -0.000759 | -0.54 | 0.5861 |
| S3_both | Dd_clean | Xminus | 0.001661 | 1.09 | 0.2758 |
| S3_both | Dminus_clean | Wplus | -0.003176 | -0.83 | 0.4044 |
| S3_both | Dminus_clean | Xplus | 0.148407 | 2.26 | 0.0239 |
| S3_both | Dminus_clean | Wminus | 0.000974 | 0.57 | 0.5663 |
| S3_both | Dminus_clean | Xminus | 0.000302 | 0.14 | 0.8890 |

Positive-side excess at k=1.96: 470 rows, 21 dates, top-five dates hold 57.9% of the excess mass. That side was pre-specified as descriptive.

## Primary kink tests

Negative side. `neg_no_kink` is the test of a single straight line.

| Spec | Outcome | Test | p |
|---|---|---|---:|
| S2_kinkC_only | Du_clean | neg_within_zero | 0.7534 |
| S2_kinkC_only | Du_clean | neg_extra_zero | 0.2872 |
| S2_kinkC_only | Du_clean | neg_no_kink | 0.5447 |
| S2_kinkC_only | Dd_clean | neg_within_zero | 0.9736 |
| S2_kinkC_only | Dd_clean | neg_extra_zero | 0.3378 |
| S2_kinkC_only | Dd_clean | neg_no_kink | 0.5694 |
| S2_kinkC_only | Dminus_clean | neg_within_zero | 0.8519 |
| S2_kinkC_only | Dminus_clean | neg_extra_zero | 0.8571 |
| S2_kinkC_only | Dminus_clean | neg_no_kink | 0.9737 |
| S3_both | Du_clean | neg_within_zero | 0.8521 |
| S3_both | Du_clean | neg_extra_zero | 0.2520 |
| S3_both | Du_clean | neg_no_kink | 0.4936 |
| S3_both | Dd_clean | neg_within_zero | 0.5860 |
| S3_both | Dd_clean | neg_extra_zero | 0.2756 |
| S3_both | Dd_clean | neg_no_kink | 0.3574 |
| S3_both | Dminus_clean | neg_within_zero | 0.5662 |
| S3_both | Dminus_clean | neg_extra_zero | 0.8890 |
| S3_both | Dminus_clean | neg_no_kink | 0.8466 |

## S4 negative-side equality

| Outcome | Test | p |
|---|---|---:|
| Du_clean | within_equal | 0.9511 |
| Du_clean | extra_equal | 0.2190 |
| Du_clean | joint_equal | 0.5815 |
| Du_clean | total_equal | 0.2375 |
| Dd_clean | within_equal | 0.3686 |
| Dd_clean | extra_equal | 0.5271 |
| Dd_clean | joint_equal | 0.5443 |
| Dd_clean | total_equal | 0.6444 |
| Dminus_clean | within_equal | 0.3973 |
| Dminus_clean | extra_equal | 0.4268 |
| Dminus_clean | joint_equal | 0.4957 |
| Dminus_clean | total_equal | 0.3195 |

## Band sensitivity, negative-side extra slope

| k | Outcome | Extra slope | t | Extra-slope p | Kink p | Rows beyond band |
|---:|---|---:|---:|---:|---:|---:|
| 1.00 | Dd_clean | 0.001242 | 1.62 | 0.1054 | 0.1110 | 42,399 |
| 1.00 | Dminus_clean | 0.000033 | 0.03 | 0.9765 | 0.4428 | 42,399 |
| 1.00 | Du_clean | 0.001275 | 1.38 | 0.1661 | 0.5575 | 42,399 |
| 1.50 | Dd_clean | 0.001295 | 1.22 | 0.2225 | 0.3108 | 22,427 |
| 1.50 | Dminus_clean | -0.000020 | -0.01 | 0.9898 | 0.6249 | 22,427 |
| 1.50 | Du_clean | 0.001275 | 1.01 | 0.3115 | 0.7145 | 22,427 |
| 1.96 | Dd_clean | 0.001661 | 1.09 | 0.2756 | 0.3574 | 13,773 |
| 1.96 | Dminus_clean | 0.000302 | 0.14 | 0.8890 | 0.8466 | 13,773 |
| 1.96 | Du_clean | 0.001963 | 1.15 | 0.2520 | 0.4936 | 13,773 |
| 2.58 | Dd_clean | 0.003193 | 1.36 | 0.1754 | 0.1990 | 8,987 |
| 2.58 | Dminus_clean | 0.000028 | 0.01 | 0.9935 | 0.8300 | 8,987 |
| 2.58 | Du_clean | 0.003221 | 1.16 | 0.2480 | 0.3763 | 8,987 |
| 3.00 | Dd_clean | 0.005174 | 1.52 | 0.1284 | 0.1344 | 6,273 |
| 3.00 | Dminus_clean | -0.000318 | -0.06 | 0.9507 | 0.8314 | 6,273 |
| 3.00 | Du_clean | 0.004856 | 1.15 | 0.2522 | 0.3316 | 6,273 |

## Within-band symmetry at k = 1.96

| Outcome | diff | se | p | Holm p |
|---|---:|---:|---:|---:|
| Du_clean | -0.000736 | 0.002197 | 0.7377 | 0.7424 |
| Dd_clean | 0.003413 | 0.003134 | 0.2760 | 0.7424 |
| Dminus_clean | -0.004149 | 0.003588 | 0.2475 | 0.7424 |

## Reading boundary

A threshold claim needs a within-band slope near zero, a positive extra slope, and rejection of equal within and extra slopes. S0 is the linear cleaned benchmark. The consensus weight is fixed, so these standard errors do not include first-stage uncertainty. The associations are descriptive.
