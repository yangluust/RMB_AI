# Baseline regression specification (draft, 2026-11-17)

New project: `lumpy forecast CNY:USD Nov 2026`. This note consolidates the
specification decisions made in discussion. It is a design document, not an
estimation result.

## 1. Notation and timing

- \(i\): institution; \(T\): target date; \(t\): observation/fixing day;
  \(h_{iTt}\): horizon in fixing days (\(\le 252\)).
- \(F_{iTt}\): forecast level (CNY per USD). Revision:
  \(\Delta_{iTt}=10000\,(\ln F_{iTt}-\ln F_{iT,t-1})\), in basis points.
- \(D^u_{iTt}=\mathbf{1}\{\Delta_{iTt}>0\}\), \(D^d_{iTt}=\mathbf{1}\{\Delta_{iTt}<0\}\),
  \(D_{iTt}=D^u_{iTt}+D^d_{iTt}\).
- \(FD_t\): daily fixing deviation in bp (positive = fixing weaker RMB than the
  model). All regressors are known at \(t\); flows end at \(t-1\).

## 2. Main exposure: 21-day rolling FD

\[
Z^{21}_t=\sum_{j=1}^{21} FD_{t-j},\qquad
Z^{21+}_t=\max(Z^{21}_t,0),\qquad
Z^{21-}_t=\max(-Z^{21}_t,0).
\]

- Fixed 21-fixing-day window, no spell-length \(L\).
- Continuous \(Z^{21+}\) and \(Z^{21-}\); no binning of Z.
- Units: bp; coefficients reported per 100 bp of 21-day accumulated FD.
- Robustness windows: 5, 10, 63, 126 fixing days.

## 3. Controls

- \(P_{iT,t-1}=\ln F_{iT,t-1}\): prior forecast level.
- \(G_{iTt}\): signed leave-one-out consensus gap at the prior date
  (own prior forecast minus consensus), in bp. Main: linear; robustness: bins
  following Lumpy Forecasts eq. (5).
- Market and basket flows, 21-day rolling and split by sign:

\[
R^{21}_t=\sum_{j=1}^{21}\Delta\ln M_{t-j},\quad
R^{21+}_t=\max(R^{21}_t,0),\quad R^{21-}_t=\max(-R^{21}_t,0),
\]

and analogously \(B^{21+}_t,B^{21-}_t\) for the basket.
- \(V_{t-1}\): lagged 20-fixing-day volatility, standardized.
- FE: institution \(\mu_i\), observation quarter \(\lambda_{q(t)}\), horizon
  \(\eta_h\) (21-day horizon bin). No target FE in the main specification.

## 4. Extensive margin (LPM)

Main equations:

\[
\begin{aligned}
D^u_{iTt}={}&\alpha_u+\beta_{u+}Z^{21+}_t+\beta_{u-}Z^{21-}_t
+\delta_u G_{iTt}+\phi_u P_{iT,t-1}\\
&+\gamma_{u1}R^{21+}_t+\gamma_{u2}R^{21-}_t
+\gamma_{u3}B^{21+}_t+\gamma_{u4}B^{21-}_t
+\gamma_{u5}V_{t-1}
+\mu_i+\lambda_{q(t)}+\eta_h+\varepsilon^u_{iTt},
\end{aligned}
\]

\[
\begin{aligned}
D^d_{iTt}={}&\alpha_d+\beta_{d+}Z^{21+}_t+\beta_{d-}Z^{21-}_t
+\delta_d G_{iTt}+\phi_d P_{iT,t-1}\\
&+\gamma_{d1}R^{21+}_t+\gamma_{d2}R^{21-}_t
+\gamma_{d3}B^{21+}_t+\gamma_{d4}B^{21-}_t
+\gamma_{d5}V_{t-1}
+\mu_i+\lambda_{q(t)}+\eta_h+\varepsilon^d_{iTt}.
\end{aligned}
\]

Derived directional summary (same RHS):

\[
D^u_{iTt}-D^d_{iTt}
=\alpha_s+\beta_{s+}Z^{21+}_t+\beta_{s-}Z^{21-}_t+\cdots+\varepsilon^s_{iTt}.
\]

- \(D^u\) and \(D^d\) are the two main probability outcomes.
- \(D^u-D^d\) is reported as a fitted directional summary and as a descriptive
  mean; it is not a separate structural object.
- \(D=D^u+D^d\) is descriptive only (total revision frequency), not a headline
  regression.
- Estimator: LPM with absorbed FE; logit as a low-base-rate robustness check.

## 5. Intensive margin (conditional on a revision)

Absolute size, separate for all/up/down:

\[
|\Delta_{iTt}|=\alpha+\beta_+Z^{21+}_t+\beta_-Z^{21-}_t
+\delta G_{iTt}+\phi P_{iT,t-1}+\cdots+\mu_i+\lambda_{q(t)}+\eta_h+\varepsilon_{iTt},
\quad D_{iTt}=1,
\]

and the same equation on \(D^u_{iTt}=1\) and \(D^d_{iTt}=1\).

Signed size:

\[
\Delta_{iTt}=\alpha+\beta_+Z^{21+}_t+\beta_-Z^{21-}_t
+\delta G_{iTt}+\phi P_{iT,t-1}+\cdots+\mu_i+\lambda_{q(t)}+\eta_h+\varepsilon_{iTt},
\quad D_{iTt}=1.
\]

- Main size outcome: bp. Robustness: \(\ln(1+|\Delta|)\) / \(\ln|\Delta|\).
- The absolute-size family has three equations (all, up, down); signed size is
  one equation.

## 6. Inference

- Main: CR1 clustered by fixing date \(t\); \(t(G-1)\) critical values.
- Robustness: two-way cluster by date and institution; HAC (Newey-West) with
  21 or 42 lags.
- Why HAC matters: \(Z^{21},R^{21},B^{21},V\) are common across rows on day \(t\)
  and are moving sums, so the effective number of independent exposure
  observations is the number of days, not the number of rows. Date clustering
  handles cross-sectional correlation but not serial correlation of a common
  daily regressor.
- Report the number of dates alongside the number of rows.

## 7. Sample

- 2017-04-07 to 2021-12-10; \(h\le252\); valid prior forecast; 21 FD lags
  available.
- Probability risk set: all valid-prior rows, including \(D=0\).
- Size sample: \(D=1\); up/down subsets \(D^u=1\), \(D^d=1\).
- The 21-day warm-up costs the first 21 FD days; report the exact first date.
- 2016 is not covered unless the advisor's deviation is reconstructed.

## 8. Main vs robustness

| Choice | Main | Robustness |
|---|---|---|
| Window | 21 fixing days | 5, 10, 63, 126 |
| Exposure | continuous \(Z^{21+},Z^{21-}\) | signed \(Z^{21}\) linear; quantile bins |
| L / age | none | age-bin FE (7 groups) |
| Consensus gap | linear | bins (paper eq. 5) |
| Volatility | level control | \(Z\times V\) interactions |
| FE | institution + quarter + horizon | + target FE; year×horizon |
| Inference | date cluster CR1 | date×institution; HAC(21/42) |
| Estimator | LPM / OLS | logit (probability); log size |

## 9. Interpretation

- \(\beta_+\): association between a 100 bp larger recent positive fixing
  deviation (RMB weaker than model) and the outcome, holding prior forecast,
  consensus gap, market/basket flows, volatility and FE fixed.
- \(\beta_-\): the analogous association for a larger recent negative deviation
  (RMB stronger than model).
- \(Z^{21}\) is a moving sum, so a 100 bp increase can be a one-day shock or a
  gradual accumulation; the coefficient is a reduced-form association, not a
  structural shock.
- No causal or real-time claim: FD is retrospective and the window is a
  measurement choice.

## 10. Remaining decisions

1. Size outcome: bp vs log bp (main vs robustness).
2. Consensus gap: linear main vs bins main.
3. Volatility interactions: include in main or robustness only.
4. Inference: date cluster main, or HAC main given the common daily regressor.
5. Target FE: exclude (main) or include (robustness).
6. Whether to add 2016 before the first estimation.
