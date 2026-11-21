# 21-day rolling baseline: aligned-sample results

Date: 2026-11-17. Module: `Baseline Regression 21d rolling/`.

Sample standard: 2017-01-04 to 2021-12-31, \(h\le252\), valid audited prior,
complete 21-day FD/market windows, basket missing days zero-contributed
(old-project rule). The 21-day warm-up drops the first incomplete dates, so the
first complete estimation date is 2017-02-09.

## Parent

| Item | Value |
|---|---:|
| Sample rows (valid prior) | 252,618 |
| Complete rows (21-day window + controls) | 243,241 |
| Complete dates | 1,174 |
| First / last complete date | 2017-02-09 / 2021-12-31 |
| Revisions | 4,545 |
| Upward / downward | 1,737 / 2,808 |
| Institutions | 90 |
| Quarters | 20 |
| Horizon bins | 12 |
| Basket zero-filled rows | 49,832 (20.5%) |
| FD-window missing rows | 9,377 |

**Basket caveat**: with the January start, some early 2017 windows have many
missing basket days (max 21); those days contribute zero, per the old-project
rule. This preserves the sample but imputes B = 0 for those windows. The
pre-alignment (April-start) sample had at most 3 missing basket days.

## Main results (21-day rolling FD)

Coefficients per 100 bp; date-clustered CR1, \(t(G-1)\).

| Model | \(Z^+\) | t | \(Z^-\) | t | N |
|---|---:|---:|---:|---:|---:|
| \(D\) | -0.0010 | -0.23 | +0.0003 | 0.12 | 243,241 |
| \(D^u\) | -0.0020 | -0.85 | +0.0015 | 0.90 | 243,241 |
| \(D^d\) | +0.0009 | 0.28 | -0.0012 | -0.84 | 243,241 |
| Signed size (bp) | -18.33 | -0.55 | +9.25 | 0.55 | 4,545 |
| Absolute size (bp) | -20.84 | -0.76 | +5.03 | 0.38 | 4,545 |
| Absolute size, up | -30.02 | -0.59 | +8.80 | 0.51 | 1,737 |
| Absolute size, down | +0.20 | 0.01 | -1.75 | -0.13 | 2,808 |

**All main coefficients are small and statistically insignificant.**

Robustness (two-way clustering, volatility interactions, linear signed G,
complete-basket windows) leaves the Z coefficients insignificant.

## Window sensitivity (probability models)

| Window | \(D\): Z+ (t) | \(D\): Z− (t) | \(D^u\): Z− (t) |
|---:|---:|---:|---:|
| 5 | -0.0087 (-1.10) | +0.0008 (0.15) | +0.0030 (0.80) |
| 10 | -0.0071 (-1.22) | +0.0020 (0.58) | +0.0023 (1.03) |
| 21 | -0.0014 (-0.31) | +0.0002 (0.09) | +0.0015 (0.86) |
| 63 | +0.0024 (0.57) | +0.0013 (1.11) | **+0.0017 (2.40)** |
| 126 | +0.0014 (0.27) | +0.0023 (1.97) | **+0.0017 (2.20)** |

At 21 days there is no effect on either side. At 63/126 days, \(Z^-\) predicts
higher upward-revision probability, consistent with convergence after
RMB-strong deviations. The positive-side \(Z^+\) effect is not recovered at any
window. Longer windows use smaller samples, so this is a sensitivity pattern,
not a structural comparison.

## Interpretation

1. The 21-day rolling FD does **not** reproduce the cumulative baseline's
   extensive-margin effect. Recent accumulation is not the relevant object.
2. The extensive-margin duration diagnostics show that cumulative Z + Lbin still has an
   asymmetric association: negative side robust, positive side partly duration.
3. The 21-day model remains useful as an appendix: "recent accumulation does not
   matter" is a clean null, but it should not be the main probability spec.
4. Basket zero-fill in early 2017 windows is a measurement assumption; the
   complete-basket robustness should be reported alongside.

## Files

- `output/parent_21d.csv.gz`
- `output/coverage.json`
- `output/codebook.json`
- `output/results.json`
- `output/coefficients.csv`
- `output/window_sensitivity.csv`
- `code/build_parent.py`, `code/run_models.py`
