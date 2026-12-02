# volatility-state dependent intensive margin

Full note · once a revision has been decided, how much it moves

lumpy forecast CNY:USD · 2026-12-03 · numbers follow the saved regressions

English companion to `intensive_state_logic_flow.pdf`. Same order, same saved numbers.

This note follows the order of the work. It starts from how large the revisions that already occurred are, then chooses the state and explains why lagged volatility stays out of the state equations, then reports signed revision \(Y\), then absolute size by sign, and closes in three sentences. The language stays plain. The numbers in Section 1 come from the saved intensive margin.

## 1. Starting point: among the revisions that already occurred, how large are they?

Extensive-margin M2 uses all 232,178 rows and asks whether that row revises. Here the question and the sample change: keep only the rows that already revised, and ask how much they move.

**Data.** \(D = 1\): 4,398 revisions, 762 dates, 79 institutions, 20 quarters, from 2017-01-12 to 2021-12-28. Upward revisions (Du): 1,681. Downward revisions (Dd): 2,717.

**Quote.** USD/CNY. A higher value is a weaker renminbi.

**Outcome.** \(Y = 10000 \times \ln(F_t / F_{t-1})\), in basis points. A positive \(Y\) moves the forecast toward a weaker renminbi. Across these 4,398 revisions the mean is −32.6 bp and the standard deviation is 286.4 bp. The absolute value \(\lvert Y\rvert\) measures how large the move is.

**Exposure.** Cumulative fixing deviation since the previous revision, split into \(Z^+\) and \(Z^-\). In the regression the unit is 100 bp.

**Specification.** \(Z^+\), \(Z^-\), duration bins (Lbin), the M2 control set, and fixed effects for institution, decision quarter, and horizon bin. Standard errors are clustered by date. The control set includes lagged volatility, `vol_z`. This equation is the replication check. Its main coefficients match the saved intensive-margin coefficients term by term. I0 in the state comparison is the baseline in Section 6.

| Result | Coefficient | Std. error | Reading |
|---|---:|---:|---|
| signed \(Y\), \(Z^+\) | <strong>−49.08</strong><sup>**</sup> | <strong>24.35</strong> | When cumulative deviation is positive and the renminbi is weaker, the revision is more negative |
| signed \(Y\), \(Z^-\) | <strong>+18.88</strong><sup>**</sup> | <strong>8.58</strong> | When cumulative deviation is negative, the revision moves positive |
| absolute value, \(Z^+\) | +5.73 | 22.80 | No size pattern |
| absolute value, \(Z^-\) | +11.89 | 8.29 | No size pattern |

Stars are two-sided p-values: one star is below 0.10, two stars below 0.05, three stars below 0.01. Coefficients and standard errors with two or three stars are in bold. Every regression table below uses this marking. Parentheses in the comparison tables are standard errors.

**Why this is the anchor.** The later state equations use the same revisions and the same fixed effects. The state module adds terms on this equation and keeps this set of revisions.

**In one sentence.** When the renminbi is already weaker than the model, institutions that revise move the forecast toward a stronger renminbi. When it is already stronger, they move the forecast toward a weaker renminbi. What moves is the direction. On absolute size the same two variables are both insignificant, so the baseline leaves “how large” unanswered.

The controls in this section include lagged volatility. Section 4 takes it out of the state equations, so −49.08 and +18.88 stay the anchor. State coefficients are read against the Section 6 baseline.

## 2. The next question

Section 1 is one average relationship over the whole sample. The next question is whether that relationship is the same when the market is in a high-volatility state.

A state enters the equation in one of two ways.

1. **Level.** Holding cumulative deviation and the other variables fixed, the average revision differs in high-volatility periods.
2. **Slope.** In high-volatility periods, revisions are more sensitive to cumulative deviation, or less sensitive.

A level gap can be carried along by two things. One is direction: upward and downward revisions sit in the same \(Y\). If high volatility only means more downward revisions, the signed average is more negative and the absolute size is larger. The other is variables that move with the state. Recent volatility is one of them; Section 4 takes it on its own.

The main test is therefore placed on the slope in advance, and it is two-sided. The side under test is fixed before the sign is seen.

**What counts as support** (written in advance): the two interactions of the state with \(Z^+\) and \(Z^-\) leave zero, and they remain under a different state measurement. Level differences are reported with them. A larger t-statistic leaves them as secondary results.

The alternative-measurement check is in Section 8. That table is the saved `output/results/spline/state_robustness.csv`, 28 rows. The controls omit `vol_z` and the duration control is the spline. The sample is still the 4,398 revisions in which a missing early-quarter state was filled from the previous quarter. It has not been re-estimated after that fill was stopped. The slope test on the current 3,630-revision ladder is in Section 6.

## 3. Which state

Quarterly realized volatility, a 20-day rolling window, an HMM of market returns, and an HMM of daily fixing deviation were compared on the same facts. On the market-volatility states, high-state revision size and disagreement are both larger. The revision-frequency gap is about zero, and forecast errors do not become larger. The fixing-deviation HMM is much weaker and looks more like policy pressure, so it stays out of the main table. The daily HMM lasts only a few days; aggregated to the quarter, it comes close to quarterly volatility.

The main state is `rt_state2`: quarterly realized volatility, two states. High and low are labeled with quarter-to-date volatility through the previous day. That volatility uses daily returns already realized inside the quarter and excludes the current day. A day is high when the standard deviation exceeds the full-sample top-30% threshold of 27.63 bp. The threshold uses the full sample, so the label is not fully real time. The size gap on the common sample is 79.4 bp. This state’s own real-time size gap is 76.3 bp. The two gaps stay as two numbers.

When fewer than 10 already realized trading days are available, that day is left unlabeled. The state is missing, and the day stays out of the later state equations. This does two things. First, it avoids look-ahead bias: high or low in the current quarter is judged only from returns that have already occurred. Later days in the quarter are not used to label the start of the quarter, and the previous quarter’s label is not filled in. Second, it gives institutions time to judge which bin the quarter is in. Only after 10 already realized trading days is quarter-to-date volatility through the previous day compared with 27.63 bp.

This leaves 3,630 revisions and 640 dates. The high state has 1,440 revisions, 39.7 percent; the low state has 2,190. The blank early-quarter days account for 768 revisions and 122 dates.

## 4. Why lagged volatility stays out of the state equations

`vol_z` is standardized 20-day realized volatility. The state is the high/low bin of realized volatility. Holding `vol_z` fixed leaves the narrower comparison “recent volatility is already the same; did the quarter cross the threshold?” That comparison is tighter than the gap between high-volatility and low-volatility periods, and it absorbs the difference the state is there to show. The state comparison therefore omits `vol_z`.

The baseline, I1, and I2 use this control set without `vol_z`, with the spline for duration, on the 3,630 revisions that have a labeled state. The five measurements use the same control set without `vol_z` and the same spline. The saved `state_robustness.csv` is still the filled sample of 4,398 revisions; see Section 8. I1 adds only the state to the baseline. The replication equation in Section 1 still includes `vol_z`. State coefficients stay separate from that equation.

Four saved estimates of the signed state coefficient sit on four specifications.

| Specification | Sample | Signed state coefficient | File |
|---|---|---|---|
| `vol_z` kept, Lbin, early quarter filled | 4,398 | −39.33 (t −2.26) | `output/with_vol_z_archive/` |
| no `vol_z`, Lbin, early quarter filled | 4,398 | −18.75 (t −1.20, p 0.230) | `output/lbin_ladder_archive/` |
| no `vol_z`, spline, early quarter filled | 4,398 | −18.81 (t −1.19, p 0.235) | `output/results/spline/state_robustness.csv` |
| no `vol_z`, spline, missing early quarter left missing | 3,630 | −43.61 (t −2.52, p 0.012) | Section 6, `I1_state_main` |

On the filled sample, −18.75 and −18.81 both stay with zero. −18.81 is the spline estimate before the fill was stopped. −18.75 is the Lbin estimate on that same filled sample. Each number stays in the file named in its row. Section 6 uses the last row. The Gelbach decomposition belongs to the first row and is retired. `state_robustness.csv` has not been re-estimated after the fill was stopped.

## 5. How the equations are ordered

| Model | Duration | `vol_z` in the controls | Added terms | What it is for |
|---|---|---|---|---|
| Replication | Lbin | kept | none | match Section 1 |
| I0 | spline \(f(L)\) | dropped | none | starting point of the state comparison |
| I1 | spline \(f(L)\) | dropped | state \(S\) | whether the level moves |
| I2 | spline \(f(L)\) | dropped | \(S \times Z^+\), \(S \times Z^-\) | main test: whether the slope changes |

\(C_0\) is the Section 1 control set, including `vol_z`, and is used only in the replication equation. \(C\) is the same set without `vol_z`, used from I0 through I2. Duration is split the same way: the replication equation uses Lbin. I0, I1, and I2 use the same natural cubic spline \(f(L)\), with internal knots at 10, 30, 70, and 150, five columns. Those five columns are the precomputed basis, merged on date, institution, and target. They are not refit on the intensive sample. The five columns are duration controls. Each column stays a control.

**Replication**

$$
Y = \alpha + \beta_+ Z^+ + \beta_- Z^- + \text{Lbin} + \gamma' C_0 + \text{FE} + \varepsilon
$$

**I0, the baseline**

$$
Y = \alpha + \beta_+ Z^+ + \beta_- Z^- + f(L) + \gamma' C + \text{FE} + \varepsilon
$$

**I1**

$$
Y = \alpha + \beta_+ Z^+ + \beta_- Z^- + \theta S + f(L) + \gamma' C + \text{FE} + \varepsilon
$$

**I2.** The main coefficients are \(\lambda_+\) and \(\lambda_-\).

$$
Y = \alpha + \beta_+ Z^+ + \beta_- Z^- + \theta S + \lambda_+ S Z^+ + \lambda_- S Z^- + f(L) + \gamma' C + \text{FE} + \varepsilon
$$

## 6. Signed revision \(Y\)

Signed \(Y\) comes first. The sample with a labeled state is 3,630 revisions and 640 dates. Before estimation, the Section 1 equation already matched the saved intensive margin term by term, so the replication holds. That equation still uses all 4,398 revisions. The comparison below starts from the baseline, called I0. I1 is compared only with I0. I2 is compared only with I1. The baseline and the later equations drop dates whose early-quarter state is missing.

**I0.** Spline \(f(L)\), and `vol_z` is out of the controls.

| Term | Coefficient | Std. error |
|---|---:|---:|
| \(Z^+\) | <strong>−50.70</strong><sup>**</sup> | <strong>24.64</strong> |
| \(Z^-\) | +18.67 | 11.47 |

The point estimates point the same way as in Section 1. When cumulative deviation is positive and the renminbi is weaker, the revision is more negative. When cumulative deviation is negative, the revision moves positive. \(Z^+\) still leaves zero. The t-statistic on \(Z^-\) is 1.63, so that coefficient stays with zero. This is the starting point for the next two steps.

**I1 against I0.** I1 adds only the state \(S\). Both \(Z\) coefficients remain: \(Z^+\) moves from −50.70 to −59.93 (t −2.42), and \(Z^-\) moves from +18.67 to +21.19 (t 1.83). The direction is unchanged.

| Term | I0 | I1 |
|---|---:|---:|
| \(Z^+\) | <strong>−50.70</strong><sup>**</sup> (<strong>24.64</strong>) | <strong>−59.93</strong><sup>**</sup> (<strong>24.76</strong>) |
| \(Z^-\) | +18.67 (11.47) | +21.19<sup>*</sup> (11.58) |
| state \(S\) |  | <strong>−43.61</strong><sup>**</sup> (<strong>17.30</strong>) |

What is added is a level. Signed revisions in the high state are 43.61 bp lower than in the low state, with t −2.52. This level leaves zero. The same coefficient on the filled sample stays with zero: −18.75 under Lbin (t −1.20) and −18.81 under the spline (t −1.19). Both are in the files listed in Section 4.

**I2 against I1.** I2 adds \(S \times Z^+\) and \(S \times Z^-\) to I1. Those two interactions are the objects of the test. In I2, \(Z^+\) and \(Z^-\) are the low-state slopes, and \(S\) is the level when both cumulative deviations are zero. Those coefficients sit in a different place from the same-named coefficients in I1, so they stay in their own columns.

| Term | I1 | I2 |
|---|---:|---:|
| \(Z^+\) | <strong>−59.93</strong><sup>**</sup> (<strong>24.76</strong>) | <strong>−74.60</strong><sup>***</sup> (<strong>28.76</strong>) |
| \(Z^-\) | +21.19<sup>*</sup> (11.58) | +28.50<sup>*</sup> (16.75) |
| state \(S\) | <strong>−43.61</strong><sup>**</sup> (<strong>17.30</strong>) | <strong>−42.05</strong><sup>**</sup> (<strong>18.60</strong>) |
| \(S \times Z^+\) |  | +61.69 (54.31) |
| \(S \times Z^-\) |  | −14.62 (18.89) |

The two interactions are +61.69 (t 1.14) and −14.62 (t −0.77). Both stay with zero. High volatility leaves the response of revisions to cumulative deviation on the same slope. The level at \(Z = 0\) is −42.05 (t −2.26). That number is the high–low gap when cumulative deviation is zero. It is a different number from the I1 coefficient −43.61.

On signed \(Y\), these two steps say: the level leaves zero, and the test that was placed on the slope in advance stays with zero. Absolute size, split by sign, is in the next section.

## 7. Absolute \(Y\)

Absolute size is split by the sign of the revision. Each side has its own I0, I1, and I2. The specification matches Section 6: spline \(f(L)\), no `vol_z` in the controls, and dates with a missing early-quarter state stay out. Positive revisions: 1,335 revisions and 345 dates; on this side \(\lvert Y\rvert = Y\). Negative revisions: 2,295 revisions and 476 dates; on this side \(\lvert Y\rvert = -Y\), and after the sign flip the coefficient is read as a magnitude.

### 7.1 Absolute \(Y\), positive revisions

**I0.**

| Term | Coefficient | Std. error |
|---|---:|---:|
| \(Z^+\) | <strong>−130.45</strong><sup>***</sup> | <strong>41.30</strong> |
| \(Z^-\) | +27.69 | 18.23 |

In the size of upward revisions, \(Z^+\) is −130.45 (t −3.16). When cumulative deviation is positive, these upward revisions are smaller. \(Z^-\) is +27.69 (t 1.52) and stays with zero.

**I1 against I0.** I1 adds only the state \(S\). \(Z^+\) moves from −130.45 to −124.24 (t −2.76), and \(Z^-\) moves from +27.69 to +27.23 (t 1.49).

| Term | I0 | I1 |
|---|---:|---:|
| \(Z^+\) | <strong>−130.45</strong><sup>***</sup> (<strong>41.30</strong>) | <strong>−124.24</strong><sup>***</sup> (<strong>44.99</strong>) |
| \(Z^-\) | +27.69 (18.23) | +27.23 (18.29) |
| state \(S\) |  | +16.33 (28.69) |

The added level is +16.33 bp, with t 0.57. Upward revisions in the high state are the same size.

**I2 against I1.** I2 adds \(S \times Z^+\) and \(S \times Z^-\) to I1. Those two interactions are the objects of the test. In I2, \(Z^+\) and \(Z^-\) are the low-state slopes, and \(S\) is the level when both cumulative deviations are zero. Those coefficients sit in a different place from the same-named coefficients in I1, so they stay in their own columns.

| Term | I1 | I2 |
|---|---:|---:|
| \(Z^+\) | <strong>−124.24</strong><sup>***</sup> (<strong>44.99</strong>) | <strong>−104.83</strong><sup>**</sup> (<strong>49.14</strong>) |
| \(Z^-\) | +27.23 (18.29) | +46.37 (30.08) |
| state \(S\) | +16.33 (28.69) | +37.75 (33.91) |
| \(S \times Z^+\) |  | −56.28 (139.07) |
| \(S \times Z^-\) |  | −31.90 (29.57) |

The two interactions are −56.28 (t −0.40) and −31.90 (t −1.08). Both stay with zero. High volatility leaves the size of upward revisions on the same slope. The level at \(Z = 0\) is +37.75 (t 1.11) and stays with zero.

On this side, size follows \(Z^+\). The state level stays with zero, and the slope stays with zero.

### 7.2 Absolute \(Y\), negative revisions

\(\lvert Y\rvert\) on negative revisions is how far the forecast was revised downward. A positive coefficient means a larger move on this side.

**I0.**

| Term | Coefficient | Std. error |
|---|---:|---:|
| \(Z^+\) | +26.36 | 24.57 |
| \(Z^-\) | +0.40 | 8.93 |

Both coefficients stay with zero. Once the revision is already downward, cumulative deviation does not pull the size apart.

**I1 against I0.** I1 adds only the state \(S\). \(Z^+\) moves from +26.36 to +34.63 (t 1.41), and \(Z^-\) moves from +0.40 to −3.61 (t −0.40).

| Term | I0 | I1 |
|---|---:|---:|
| \(Z^+\) | +26.36 (24.57) | +34.63 (24.54) |
| \(Z^-\) | +0.40 (8.93) | −3.61 (8.95) |
| state \(S\) |  | <strong>+60.96</strong><sup>***</sup> (<strong>17.41</strong>) |

The added level is +60.96 bp, with t 3.50. Downward revisions are larger in the high state.

**I2 against I1.** The objects of the test are again the two interactions. In I2, \(Z\) and \(S\) stay in their own columns, separate from the same-named I1 coefficients.

| Term | I1 | I2 |
|---|---:|---:|
| \(Z^+\) | +34.63 (24.54) | <strong>+60.56</strong><sup>**</sup> (<strong>25.64</strong>) |
| \(Z^-\) | −3.61 (8.95) | −6.22 (10.67) |
| state \(S\) | <strong>+60.96</strong><sup>***</sup> (<strong>17.41</strong>) | <strong>+66.43</strong><sup>***</sup> (<strong>19.33</strong>) |
| \(S \times Z^+\) |  | −87.78 (60.32) |
| \(S \times Z^-\) |  | +5.71 (18.59) |

The two interactions are −87.78 (t −1.46) and +5.71 (t 0.31). Both stay with zero. The level at \(Z = 0\) is +66.43 (t 3.44). That number is the high–low gap when cumulative deviation is zero. It is a different number from the I1 coefficient +60.96.

On this side, downward revisions are larger in the high state. The slope stays with zero.

## 8. What remains under five measurements

Section 2 wrote the bar in advance: the interactions of the state with \(Z^+\) and \(Z^-\) leave zero, and they remain under a different state measurement. This section puts the saved `state_robustness.csv` against that bar. The file has 28 rows. The controls omit `vol_z` and the duration control is the spline. The sample is the 4,398 revisions and 762 dates in which a missing early-quarter state was filled from the previous quarter. Section 6 uses the separate sample of 3,630.

Parentheses are t-statistics.

| State | I1, \(Y\) | I1, absolute | I2, state \(\times Z^+\) | I2, state \(\times Z^-\) |
|---|---:|---:|---:|---:|
| main `rt_state2` | −18.81 (−1.19) | +30.63 (2.30) | 34.56 (0.63) | 7.28 (0.46) |
| expanding `exp_state2` | −8.73 (−0.46) | +34.06 (2.33) | 26.70 (0.48) | 6.79 (0.42) |
| lagged quarter `lag_state2` | absorbed by quarter FE | absorbed by quarter FE | 43.17 (0.68) | 22.96 (1.19) |
| quarterly HMM | absorbed by quarter FE | absorbed by quarter FE | 20.16 (0.40) | −1.03 (−0.06) |
| lag-20 | absorbed by quarter FE | absorbed by quarter FE | 33.21 (0.74) | −18.07 (−1.05) |

The signed slope interactions stay with zero under all five measurements. The bar that was placed on the slope, and that asked the result to remain under another measurement, has no interaction that leaves zero in this table. The absolute level leaves zero for both states that vary inside the quarter: the main state has t 2.30, and the expanding state has t 2.33.

Three of the 28 rows have \(p < 0.05\). Two are the absolute level terms above: the main state has p 0.022, and the expanding state has p 0.020. The third is lag-20, the state \(\times Z^+\) term in the absolute equation: −102.59, t −2.26, p 0.024. It is one cell among the interaction tests.

The lagged quarter, the quarterly HMM, and lag-20 move at the same frequency as `decision_quarter`. Their main effects are absorbed, and only the interactions with \(Z\) are estimated.

## 9. Conclusion

On the 3,630 revisions with a labeled state, the result is three sentences. The high-volatility state here is the high state in the tables above: quarter-to-date volatility through the previous day exceeds 27.63 bp. The other bin is the low-volatility state.

The first sentence is about the slope. The question is whether, in the high-volatility state, the response of revisions to cumulative deviation switches to another slope. The two coefficients in I2 are \(S \times Z^+\) and \(S \times Z^-\): +61.69 (t 1.14) and −14.62 (t −0.77). Both stay with zero. Another 100 bp of cumulative deviation leaves the change in the revision in the high-volatility state in line with the low-volatility state. The five measurements in Section 8 are the filled sample. The signed slope interactions in that table likewise stay with zero.

The second sentence is about the average level. The question is whether signed revisions in the high-volatility state are more negative overall. The I1 state coefficient is −43.61 bp (t −2.52) and leaves zero. More negative means the forecast is revised toward a stronger renminbi. This is the average gap between the high and low bins, before the split by revision direction.

The third sentence splits that average gap by revision direction, with one absolute-value regression on each side. On every downward revision, 2,295 revisions, the move is toward a stronger renminbi. The high-volatility-state coefficient is +60.96 bp (t 3.50): in the high-volatility state these downward revisions are larger. On every upward revision, 1,335 revisions, the move is toward a weaker renminbi. The high-volatility-state coefficient is +16.33 bp (t 0.57) and stays with zero: the size of upward revisions is the same in the two volatility states. The two sides are estimated separately. No equality test of the two state coefficients was run.

## Appendix. Five things still open

Five items belong with the current reading.

| Item | Fact | How to read it |
|---|---|---|
| The five measurements are still the filled sample | They were not re-estimated after the fill stopped. `state_robustness.csv` has 4,398 revisions; Section 6 has 3,630 | Read Section 8 on its own sample. It is not the robustness check for Section 6 |
| Two-way clustering was not run | The specification names date × company as robustness | Standard errors are clustered by date only |
| The winsorized regression was not run | The sample contains `Y_winsor`; the estimates use raw \(Y\) | The main result is not winsorized |
| There is no separate verifier | There is no `verify_models.py` | The check in hand is the I0 gate |
| `kink_tests.csv` is absent | The current module does not estimate the kink; neither archived I3 writes a file under that name | Do not cite `kink_tests.csv` |

The Gelbach decomposition is retired. It belongs to the −39.33 specification that still controlled `vol_z`, and it is not part of this note.
