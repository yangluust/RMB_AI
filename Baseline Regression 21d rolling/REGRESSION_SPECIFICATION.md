# Baseline regression: 21-day rolling FD

Status: specification agreed 2026-11-17; parent construction in progress.

## Scope

Clean restart of the seven baseline models on the CNY/USD forecast panel:
three revision-probability equations (\(D\), \(D^u\), \(D^d\)), one signed
revision-size equation, and three absolute-size equations (all, up, down).
The main exposure is a fixed **21-fixing-day rolling FD**. No 2016.

## Observation unit and sample

- One row: institution \(i\) × target \(T\) × fixing day \(t\).
- Sample: 2017-01-04 to 2021-12-31; \(h\le252\); current and audited prior
  forecast available; prior positive. The 21-day rolling window drops the first
  incomplete dates, so the effective first estimation date is later.
- Complete 21-day sample: **243,241 rows / 1,174 dates**; first complete date
  2017-02-09. Early 2017 windows with many missing basket days are zero-filled
  per the old-project rule; report the complete-basket robustness.
- Probability sample: all valid rows, including inaction (\(D=0\)).
- Size samples: \(D=1\); up \(D^u=1\); down \(D^d=1\).
- First reports without a valid prior are excluded; same-value updates are
  non-revisions.

## Outcomes

\[
Y_{iTt}=10{,}000\,[\ln F_{iTt}-\ln F_{iT,t-1}]\ \text{(bp)},\quad
D^u=\mathbf{1}\{Y>0\},\ D^d=\mathbf{1}\{Y<0\},\ D=D^u+D^d.
\]

- Probability: LPM for \(D\), \(D^u\), \(D^d\).
- \(D^u-D^d\): derived directional summary (coefficient difference under the
  same LPM design), plus a direct-fit check.
- Signed size: \(Y\) on \(D=1\).
- Absolute size: \(|Y|\) on \(D=1\), \(D^u=1\), \(D^d=1\), in bp.

## Main exposure

\[
Z^{21}_t=\sum_{j=1}^{21}FD_{t-j},\quad
Z^{21+}_t=\max(Z^{21}_t,0),\quad
Z^{21-}_t=\max(-Z^{21}_t,0).
\]

- FD is the daily fixing deviation in bp; the window ends at \(t-1\).
- Fixed 21 fixing days; no spell-length \(L\).
- Units: 100 bp (\(Z^{21}/100\)); coefficients per 100 bp.

## Controls

- \(P_{iT,t-1}=\ln F_{iT,t-1}\).
- Consensus gap \(G_{iTt}\): `pre_revision_consensus_gap_log` × 10,000 / 100
  (100 bp units); split \(G^+=\max(G,0)\), \(G^-=\max(-G,0)\). Main split;
  linear signed robustness.
- Market and basket: 21-day rolling sums ending at \(t-1\), split after
  summing:
  \[
  R^{21}_t=\sum_{j=1}^{21}\Delta\ln M_{t-j},\quad
  R^{21+}=\max(R^{21},0),\quad R^{21-}=\max(-R^{21},0),
  \]
  and analogously \(B^{21+},B^{21-}\).
- Basket missing days: **old-project rule — missing daily basket log change
  contributes zero before accumulation**. Count missing days in the window and
  flag the row. FD and market windows must be complete; do not zero-fill them.
- \(V_{t-1}\): lagged 20-day volatility, standardized on unique dates in the
  sample before complete-case filtering, `ddof=0`.

## Fixed effects and inference

- FE: institution (`company`), observation quarter (`decision_quarter`),
  horizon bin (`horizon_month_21d`). No target FE in the main specification.
- Main SE: date-clustered CR1, \(t(G-1)\).
- Robustness: two-way date × institution cluster; HAC(21/42) reported if
  implemented.
- Equal institution-target-date weights.

## Main vs robustness

| Choice | Main | Robustness |
|---|---|---|
| Window | 21 fixing days | 5, 10, 63, 126 |
| Basket missing | zero contribution | complete 21-day window |
| Consensus gap | \(G^+,G^-\) | linear signed \(G\) |
| Volatility | level control | \(Z^+V\), \(Z^-V\) interactions |
| FE | institution + quarter + horizon | + target FE |
| Inference | date cluster | date × institution |
| Size outcome | bp | — |

## Module layout

```text
Baseline Regression 21d rolling/
  AGENTS.md
  REGRESSION_SPECIFICATION.md
  config/parent.json
  code/build_parent.py
  code/run_models.py
  code/verify_models.py
  output/parent_21d.csv.gz
  output/coverage.json
  output/codebook.json
  output/results.json
```
