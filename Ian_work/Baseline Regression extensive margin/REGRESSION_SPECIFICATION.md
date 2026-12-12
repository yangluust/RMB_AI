# Extensive margin: duration vs accumulation diagnostics

This module owns the M2 extensive margin (M1–M4). The `Baseline Regression 21d rolling/` module is a separate exposure experiment and is not part of this module.

Status: shared parent built; M1–M4 estimated, 2026-11-17.

Purpose: separate the **cumulative-FD association** from **spell duration** in the
revision-probability extensive margin. Probability only; no size models.

## Baseline sample standard and parent

- One row: institution \(i\) × target \(T\) × fixing day \(t\).
- Window: **2017-01-04 to 2021-12-31**. This exactly matches the old net-Z
  baseline's actual sample; 2016 is not available.
- **Base sample**: \(h\le252\); audited prior available and positive; first
  reports excluded; cumulative Z available; controls (G, prior, R/B, V)
  available. This gives **232,178 rows / 1,216 dates** (84 institutions,
  20 quarters), the same sample as the old net-Z baseline.
- M1 uses the base sample. M2/M4 add Lbin, which is available for all base rows
  (232,178 / 1,216). M3 additionally requires daily Z: **232,165 rows /
  1,214 dates**. The four-model intersection is 232,165 / 1,214, reported as a
  common-sample robustness.
- FE: institution (`company`), observation quarter (`decision_quarter`), horizon
  bin (`horizon_month_21d`).
- Inference: date-clustered CR1, \(t(G-1)\); two-way date × institution as
  robustness.
- Outcomes: \(D^u\), \(D^d\), \(D^u-D^d\); \(D\) descriptive only. LPM.

## Variables

### Cumulative exposure

\[
Z^{cum}_{iTt}=\frac{1}{100}\sum_{\tau\in(\text{reset}_{iTt},\,t-1]}FD^{bp}_\tau,
\quad
Z^{cum+}=\max(Z^{cum},0),\quad
Z^{cum-}=\max(-Z^{cum},0).
\]

- From the cumulative net-FD panel; sum then split; 100 bp units.
- Only complete intervals with non-missing cumulative FD enter the base sample.

### Daily exposure

\[
Z^{daily}_{t-1}=FD^{bp}_{t-1}/100,\quad
Z^{daily+}=\max(Z^{daily}_{t-1},0),\quad
Z^{daily-}=\max(-Z^{daily}_{t-1},0).
\]

- Common across rows on day \(t\); one-day flow, known at \(t\).

### Spell length and Lbin dummies

\(L_{iTt}\) = fixing days since the last revision
(`fixing_days_since_previous_forecast_reset`).

Eight bins, right-closed:

\[
(0,10],(10,15],(15,21],(21,42],(42,63],(63,105],(105,147],(147,\infty).
\]

- Labels: `1-10` (reference), `11-15`, `16-21`, `22-42`, `43-63`, `64-105`,
  `106-147`, `148+`.
- **Lbin dummies, not absorbed FE**, so M4 can report the hazard shape.
- Rationale: the raw hazard rises from 0.44% (1–10) to 3.39% (16–21), peaks at
  2.90% (22–42), then declines; 21-day bins would mix the early rise.
- 1–5 / 5–10 are kept for descriptive hazard plots, not as separate regression
  bins: (0,5] has only 31 revision days (69 revisions), too few for a stable
  reference.

### Controls

- \(P_{iT,t-1}=\ln F_{iT,t-1}\) (audited prior).
- \(G^+=\max(G,0)\), \(G^-=\max(-G,0)\), where
  \(G=\texttt{pre\_revision\_consensus\_gap\_log}\times100\) (100 bp units).
- 21-day rolling market and basket sums ending at \(t-1\), split after summing:
  \(R^+,R^-,B^+,B^-\), in 100 bp units
  (\(R=10000\sum m/100\), likewise basket).
- Basket missing daily log changes contribute zero before rolling (old-project
  rule); count and flag missing days.
- \(V\): lagged 20-day volatility, standardized on unique sample dates before
  complete-case, `ddof=0`.

## Four models

All use the same base standard, controls and FE; M1 uses the base sample, M2/M4 add Lbin, M3 adds daily Z. Report per-model N.

### M1: cumulative Z, no L

\[
Y_{iTt}=\alpha+\beta_+Z^{cum+}_{iTt}+\beta_-Z^{cum-}_{iTt}
+\gamma'X_{iTt}+\mu_i+\lambda_{q(t)}+\eta_h+\varepsilon_{iTt}.
\]

### M2: cumulative Z + Lbin dummies

\[
Y_{iTt}=\alpha+\beta_+Z^{cum+}_{iTt}+\beta_-Z^{cum-}_{iTt}
+\sum_{b\neq\text{1-10}}\delta_b\mathbf{1}\{L_{iTt}\in b\}
+\gamma'X_{iTt}+\mu_i+\lambda_{q(t)}+\eta_h+\varepsilon_{iTt}.
\]

### M3: daily Z + Lbin dummies

\[
Y_{iTt}=\alpha+\beta_+Z^{daily+}_{t-1}+\beta_-Z^{daily-}_{t-1}
+\sum_{b\neq\text{1-10}}\delta_b\mathbf{1}\{L_{iTt}\in b\}
+\gamma'X_{iTt}+\mu_i+\lambda_{q(t)}+\eta_h+\varepsilon_{iTt}.
\]

### M4: Lbin only

\[
Y_{iTt}=\alpha+\sum_{b\neq\text{1-10}}\delta_b\mathbf{1}\{L_{iTt}\in b\}
+\gamma'X_{iTt}+\mu_i+\lambda_{q(t)}+\eta_h+\varepsilon_{iTt}.
\]

## How to read the ladder

| Pattern | Interpretation |
|---|---|
| M1 significant; M2 Z dies; M4 L strong | consistent with duration, not proof |
| M1 significant; M2 Z dies; M4 L weak | collinearity, not duration |
| M3 daily Z significant | recent flow matters; cumulative null is about accumulation |
| M3 null; M4 L strong | neither flow nor accumulation; age/hazard dominates |

Do not write "proved duration": cumulative Z and L are mechanically related.
Write "the cumulative association is not robust to spell-age controls".

## Layout

```text
Baseline Regression extensive margin/
  AGENTS.md
  REGRESSION_SPECIFICATION.md
  config/diagnostics.json
  code/build_panel.py
  code/run_model.py
  output/parent_diagnostics.csv.gz
  output/coverage.json
  output/codebook.json
  M1 Cumulative Z/
  M2 Cumulative Z plus L/
  M3 Daily Z plus L/
  M4 L only/
```
