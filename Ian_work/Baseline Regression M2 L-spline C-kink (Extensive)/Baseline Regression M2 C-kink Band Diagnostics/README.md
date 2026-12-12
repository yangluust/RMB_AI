# C-kink band diagnostics: logic flow / C-kink 噪声带诊断：逻辑流

This folder contains a short narrative note on the C-kink band diagnostics and the related robustness checks. It is **not** a project-wide overview; it only covers this part of the project.

- **`C-kink_band_diagnostics_CN.pdf`** — Chinese, A4, 6 pages.
- **`C-kink_band_diagnostics_EN.md`** — English Markdown, same content and same order.

The two files are one-to-one: 10 sections plus two appendices. They walk through the null noise band, why the data reject iid, the symmetric LRV band (and why no drift), the kink construction, the L spline, S3 and its validation checks, the symmetry test, robustness, and what the evidence does and does not support.

The numerical outputs discussed here are in:

```text
Baseline Regression M2 L-spline C-kink (Extensive)/RESULTS.md
Baseline Regression M2 L-spline C-kink (Extensive)/robustness check/ROBUSTNESS_RESULTS.md
Baseline Regression M2 L-spline C-kink (Extensive)/output/results/
Baseline Regression M2 L-spline C-kink (Extensive)/SYMMETRY_RESULTS.md
```

Local supporting evidence:

- `diagnostics/` — adapted `01_diagnostics.py` plus `diagnostics.json` and `band_calibration.csv` for the iid/coverage numbers in §2–§4, including the five iid tests in §3.3 (Ljung–Box levels/squared, ARCH–LM, runs, first-vs-second-half KS).
- `diagnostics/symmetry_support.csv` — row/date support and the top-5-date share for the 24.6% X+ concentration claim in the appendix.

Last updated: 2026-11-27.
