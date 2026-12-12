# Probability-model review: Lumpy Forecasts vs the current baseline

Date: 2026-11-17. Read-only design note. Reference: Baley and Turen,
*Lumpy Forecasts* (2026-08), Section 2.7 and equation (5); current baseline
`Baseline Regression 20261015ver net Z` probability models.

## 1. What the paper's probability model does

Equation (5), estimated by LPM:

\[
\Pr[\Delta f^i_{t,h}\neq 0]
=\alpha_0+\sum_{b=1}^{B}\alpha_b\,\mathbf{1}\{c^i_{t,h}\in b\}
+\vartheta_i+\vartheta_h+\vartheta_t+\varpi^i_{t,h}
\]

- State variable: **consensus gap** \(c^i_{t,h}=f^i_{t,h+1}-F_{t,h}\)
  (own forecast minus the consensus), split into **15 equally sized bins**,
  with the middle bin omitted. Extreme bins are below \(-1.3\%\) or above
  \(+1.3\%\).
- **Separate regressions for upward and downward revisions**; the paper also
  reports the probability of any revision.
- FE: forecaster \(i\), horizon \(h\), year \(t\). The text says the
  year-horizon FE absorb actual inflation realizations; the equation writes
  additive forecaster + horizon + year. Treat the exact FE set as
  "forecaster + horizon + year, possibly year × horizon".
- SE: robust, clustered at the **time, horizon and forecaster** levels.
- Findings: the probability of a revision rises with the absolute gap; the
  direction depends on the gap sign. Positive gaps raise downward revisions and
  lower upward revisions; negative gaps do the opposite. This is the
  asymmetry the paper emphasizes.
- The paper also documents a **downward-sloping hazard by forecast age**:
  probability of revision ≈ 0.5 at one month, < 0.3 after six months, ≈ 0.1 at
  eleven months, controlling for forecaster and year heterogeneity.
- Sample: Bloomberg annual inflation forecasts, 2010–2019, monthly, 9,562
  observations, about 100 forecasters per year. Unconditional revision
  frequency ≈ 43%.
- Intensive margin: conditional on a revision, revision size on the same gap
  bins.

## 2. Comparison with our baseline probability models

| Dimension | Lumpy Forecasts (eq. 5) | Current net-Z baseline | Assessment |
|---|---|---|---|
| Functional form | LPM | LPM | ✅ aligned |
| Outcome | any revision, plus separate up/down | \(D\), \(D_u\), \(D_d\) separately, but \(D\) is the headline | ⚠️ use \(D_u,D_d\) as headline; \(D\) descriptive only |
| State variable | 15 bins of signed consensus gap | linear \(Z^+=\max(Z,0)\), \(Z^-=\max(-Z,0)\) | ⚠️ linear kink imposes symmetry/constant slope; paper uses bins |
| Asymmetry | separate up/down + sign-dependent bin effects | separate equations, but the kink is at zero only | ⚠️ bins capture richer asymmetry |
| Dynamics / age | hazard by forecast age; 0.5 → 0.1 | no age control; cumulative FD is mechanically tied to age | ❌ add age bins/FE; this is the paper's central fact |
| Consensus | consensus gap is the state variable | own prior only; no consensus gap | ❌ add signed LOO consensus gap as control/state |
| Market/basket controls | not applicable (inflation) | \(\lvert R\rvert,\lvert B\rvert\) (unsigned) | ⚠️ use \(R^+,R^-,B^+,B^-\) |
| FE | forecaster + horizon + year (possibly year×horizon) | institution + quarter + horizon | ✅ keep; test target FE and year×horizon |
| Clustering | time × horizon × forecaster | date only | ⚠️ at least date × institution; consider horizon |
| Sample | monthly 2010–2019, annual inflation | daily 2017–2021, CNY/USD, \(h\le252\) | adapt, not copy |

## 3. What the current baseline does well

1. LPM is the same functional form the paper uses; no need to switch to logit as
   the main model.
2. Separate \(D_u\) and \(D_d\) already exist; the paper's separate up/down
   regressions support this.
3. Institution and horizon FE are the right analogues of forecaster and horizon
   FE; quarter FE is finer than the paper's year FE.
4. Date-clustered inference is mandatory because the exposure is daily; the
   paper's multiway clustering is a useful strengthening.

## 4. What is problematic

1. **Undirected \(D=D_u+D_d\) as the headline.** The paper runs separate up/down
   equations; our audits show the undirected probability hides directional
   switching. Use \(D_u\), \(D_d\) and \(D_u-D_d\); keep \(D\) descriptive.
2. **No age/hazard control.** The paper's hazard falls from 0.5 to 0.1 with age.
   Our cumulative FD is computed over the interval since the last revision, so it
   is mechanically correlated with age and with the revision hazard. The duration
   battery already showed that the undirected cumulative effect collapses once
   age is controlled. This is the single biggest specification gap.
3. **Linear \(Z^+/Z^-\) instead of bins.** The paper uses 15 bins of the signed
   state, which captures nonlinearity and sign-dependent asymmetry. Our
   \(Z^+=\max(Z,0)\), \(Z^-=\max(-Z,0)\) imposes a kink at zero and a constant
   slope on each side.
4. **No consensus gap.** The paper's state variable is the consensus gap, and it
   is a first-order driver of revision probability. Our baseline controls only
   the own prior forecast. Omitting it can load the FD coefficient with strategic
   alignment.
5. **Unsigned market/basket controls.** The paper's state is signed; our
   \(\lvert R\rvert,\lvert B\rvert\) discard direction. Use \(R^+,R^-,B^+,B^-\).
6. **Date-only clustering.** The paper clusters time, horizon and forecaster.
   Add institution (and possibly horizon) clustering.

## 5. Recommended new baseline probability specification

### Outcomes

\[
Y_{iTt}\in\{D^u_{iTt},\;D^d_{iTt},\;D^u_{iTt}-D^d_{iTt}\}
\]

- Main: \(D^u\), \(D^d\), \(D^u-D^d\).
- \(D=D^u+D^d\) only as a descriptive "total revision frequency" and as an
  accounting check.

### State variable and functional form

Use **bins of the signed state**, following equation (5):

\[
\Pr(Y_{iTt}=1)=\alpha+\sum_{b}\beta_b\,\mathbf{1}\{X_{iTt}\in b\}
+\gamma_1 G_{iTt}+\gamma_2 P_{iT,t-1}
+\gamma_3 R^+_{iTt}+\gamma_4 R^-_{iTt}
+\gamma_5 B^+_{iTt}+\gamma_6 B^-_{iTt}
+\gamma_7 V_{t-1}+\mu_i+\lambda_{q(t)}+\eta_{h(i,T,t)}+\varepsilon_{iTt}
\]

- \(X\): signed fixing deviation. **Main exposure: the 21-day rolling FD**
  (fixed length, not reset-dependent), binned into 9–15 bins: e.g.,
  \(\le-100,-100\text{ to }-75,\dots,\ge+100\) log bp, or quantile bins.
  Middle bin omitted; plot the bin coefficients (paper Figure IVa style).
- Robustness: **cumulative net FD** binned, with **age bins/FE**; this tests
  whether the cumulative result survives the duration control.
- \(G\): signed leave-one-out consensus gap (own forecast minus consensus),
  binned or linear. Our FE panel already has `pre_revision_consensus_gap_log`
  and `loo_consensus_*` fields; use the lagged prior-date consensus.
- \(P\): log own prior forecast.
- \(R^\pm,B^\pm\): signed cumulative or rolling market/basket movements.
- \(V\): lagged 20-day volatility; interactions with the state can be added at
  q25/q50/q75, not only at \(V=0\).
- FE: institution + quarter + horizon; test target FE and year×horizon.
- Clustering: at least **date × institution**; consider date × horizon.
- LPM main; logit as a low-base-rate robustness check (the paper uses LPM).
- **Age controls**: include fixing-day age bins (1–5, 6–10, 11–20, 21–40,
  41–80, >80) or age FE in all cumulative-FD specifications. Also report the
  raw hazard by age (revision rate by age bin) as a descriptive, following
  Figure IIIb.

### Sample

- Start with 2017-04–2021-12, \(h\le252\), 84 institutions, 22 targets.
- Add 2016 if the advisor's deviation can be reconstructed; otherwise state the
  limitation.
- All horizons as robustness, not the main sample.

## 6. What not to copy from the paper

- The paper's state variable is the **consensus gap** for annual inflation
  forecasts; our treatment is the **fixing deviation**. Use the paper's
  functional form (bins, separate up/down, age, FE, clustering), not its
  variable definition.
- The paper's monthly frequency and 43% revision rate are not comparable to our
  daily 1.8% revision rate; do not import its hazard levels, only the shape and
  the need to control for age.
- The paper's year FE absorbs annual inflation realizations; our quarter FE is a
  different object. Keep quarter FE and test year×horizon as an alternative.

## 7. Open decisions

1. Main exposure: 21-day rolling FD bins vs age-normalized cumulative FD bins.
2. Bins: fixed-width (100 bp) vs quantile; how many bins given 4,398 revisions.
3. Consensus gap: linear vs bins; prior-date LOO consensus definition.
4. Target FE: include or test only.
5. Clustering: date × institution vs date × institution × horizon.
6. Whether to add 2016 before the first estimation.
