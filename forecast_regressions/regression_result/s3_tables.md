# Replicated S3 tables

Main text, raw revision direction. Sample 232,178 rows / 1,216 dates.

| Spec | outcome | $W^-$ (within) | $X^-$ (extra beyond) | Two-sided p |
|---|---|---:|---:|---:|
| S3 | Du | 0.000268 (0.23) | **0.003698 (1.94)** | **0.0529** |
| S3 | Dd | −0.000680 (−0.49) | 0.000158 (0.12) | 0.904 |
| S3 | Dminus | 0.000948 (0.56) | 0.003540 (1.57) | 0.117 |

Kink test: S3 Du p=0.208; S3 Dminus p=0.466.

Appendix, consensus weight 0.4221. Sample 231,446 rows / 1,216 dates.

| Spec | outcome | $W^-$ (within) | $X^-$ (extra beyond) | Two-sided p |
|---|---|---:|---:|---:|
| S3 | Du | 0.000215 (0.19) | 0.001963 (1.15) | 0.252 |
| S3 | Dd | −0.000759 (−0.54) | 0.001661 (1.09) | 0.276 |
| S3 | Dminus | 0.000974 (0.57) | 0.000302 (0.14) | 0.889 |

Kink test: S3 Du p=0.494; S3 Dminus p=0.847.

## Comparison with the saved results

Wminus and Xminus match the saved JSON within 1e-8, t-statistics within 1e-6, and the negative-side kink tests within 1e-6. Both samples match.
