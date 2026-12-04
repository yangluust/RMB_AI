# Advisor A−T extensive check: replication results

Date: 2026-11-16. New project. Script `code/at_extensive/build_at_extensive.py`;
independent check `code/at_extensive/verify_at_extensive.py`; outputs in this
folder.

## Specification

\[
(A-T)_t=\alpha+\beta\,L.dev_{t-1}+\rho (A-T)_{t-1}
+\gamma_1 \Delta\ln M_{t-1}+\gamma_2 \Delta\ln B_{t-1}
+\delta_{year}+\varepsilon_t
\]

- \(A-T_t=(\#\text{Against rows}_t-\#\text{Trust rows}_t)/\#\text{active rows}_t\);
  one institution–target row is one event; a company revising two targets is two rows.
- Against = revision opposite to the lagged deviation sign; Trust = same sign.
- \(L.dev_{t-1}\): advisor's CNY level deviation, lagged one fixing day.
- Controls: lagged \(A-T\), lagged market log change, lagged basket log change,
  year FE; White HC1 standard errors.
- Main sample: days with at least one revision and non-missing controls.
  Robustness: all days, zero-revision days set to \(A-T=0\).
- Sample window: 2017-04-07 to 2021-12-10, \(h\le252\), 84 institutions,
  22 targets.

## Results

Coefficient on \(L.dev_{t-1}\) (per 1 CNY level deviation):

| Sample | Our estimate | t | N | Advisor | Advisor t | Advisor N |
|---|---:|---:|---:|---:|---:|---:|
| Full, revision days | +0.240 | 0.89 | 645 | -0.128 | -1.09 | 898 |
| \(dev<0\) | **-0.995** | **-2.81** | 328 | **-0.714** | **-3.60** | 538 |
| \(dev>0\) | +0.447 | 0.67 | 317 | +0.139 | 0.58 | 360 |
| Full, all days | +0.137 | 0.72 | 995 | — | — | — |
| \(dev<0\), all days | **-0.791** | **-2.95** | 500 | — | — | — |
| \(dev>0\), all days | +0.238 | 0.48 | 495 | — | — | — |

Mean \(A-T\): 0.0041 in the main sample (advisor's shares are 0.002–0.011).

## Interpretation

1. **The negative-deviation side replicates.** Our \(-0.995\) (\(t=-2.81\)) has
   the same sign as her \(-0.714\) (\(t=-3.60\)) and is somewhat larger. This is
   the side she emphasizes: a stronger RMB fixing predicts more "against"
   revisions (upward revisions, expecting RMB to weaken back).
2. **The positive side has the same sign but is insignificant** (+0.447 vs
   +0.139, both n.s.).
3. **The full-sample linear slope is not comparable.** \(A-T\) is defined so
   that Against = up revisions when \(dev<0\), but Against = down revisions when
   \(dev>0\). The full-sample linear coefficient mixes a V-shaped relationship;
   the subsample slopes are the meaningful objects. Her full-sample -0.128 and
   our +0.240 are both insignificant and should not be read as opposite results.
4. **Robustness:** keeping zero-revision days as \(A-T=0\) gives \(-0.791\)
   (\(t=-2.95\)) on the negative side; the conclusion does not depend on the
   sample filter.
5. **Magnitude difference** (ours ~40% larger on the negative side) is consistent
   with the sample gap: we have no 2016, 84 vs 114 institutions, 22 vs 31
   targets, and \(h\le252\) vs all horizons. This is a partial replication, not
   a bit-for-bit reproduction.

## Specification choices and caveats

- Denominator/level: row-level active institution–target rows. The deck does not
  document the denominator; this is a user-confirmed choice, not recovered fact.
- Deviation: the advisor's CNY level deviation file, copied from the legacy
  discrepancy analysis. It starts in 2017; **2016 cannot be covered**.
- Market and basket controls use \(t-1\) (information before the forecast
  update); the deck's exact timing is undocumented.
- All estimates are conditional associations; no causal or real-time claim.
- \(A-T\) is a daily aggregate; no forecaster/target FE is possible. Year FE is
  the finest time FE with a daily regressor.

## Verification

`verification.json`:

- Independent \(A-T\) from the packaged FE panel (`revision_level_panel`) matches
  the audited-panel version on all 1,141 days: max absolute difference
  \(9.7\times10^{-17}\).
- Manual OLS with year dummies and HC1 reproduces the negative-side coefficient
  and SE to \(2.6\times10^{-15}\).
- Bounds, row-count identity, no \(dev=0\) days: all pass.

## Files

- `daily_at_panel.csv` — daily active/up/down/Against/Trust counts, \(A-T\),
  lagged controls.
- `results.json` — six model fits, counts, specification, limitations.
- `coefficients.csv` — coefficient table.
- `run_metadata.json` — config/code/input hashes and runtime.
- `verification.json` — independent checks.
