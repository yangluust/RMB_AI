# From the “noise band” to the kink: the full logic flow

*Complete version · one path from M2 to the kink*  
*lumpy forecast CNY:USD · 2026-11-27*

**Note:** This document follows the project's actual practice and walks through the logic from M2 to the kink: first the noise band under the null, then how the data force us to adjust it, and finally how the kink and the L spline are implemented. Plain language; all numbers come from saved project outputs. The final appendix repeats §§7–9 on consensus-weight-adjusted revision directions ($c=0.4221$).

---

## 1. Starting point: what M2 is asking

**Data:** 2017-01-04 – 2021-12-31, 232,178 rows / 1,216 fixing dates / 4,398 revisions (Du 1,681, Dd 2,717).

**Outcomes** (extensive margin, LPM):

- $Du$: probability of an upward revision of the USD/CNY forecast (= expected weaker RMB);
- $Dd$: probability of a downward revision;
- $D^-=Du-Dd$: net direction.

**Exposure:** cumulative FD from the last revision through $t-1$, denoted $Z$, split into $Z^+=\max(Z,0)$ and $Z^-=\max(-Z,0)$.

**M2:** $Z^+,Z^-$ + eight Lbin bins (reference 1–10, seven dummies) + controls + FE (company, decision_quarter, horizon_bin); date-clustered CR1.

**M2 results** (probability change per 100bp):

| Result | Coef. | t | How to read |
|---|---:|---:|---|
| Du on $Z^-$ | +0.154 | 2.61 | Larger negative cumulative deviation → higher upward-revision probability |
| Dminus on $Z^-$ | +0.150 | 1.99 | Same sign for the net direction; marginal |
| Du on $Z^+$ | null | — | No association on the positive side |
| Dd | null | — | No independent signal in the downward channel |

**Why M2 is the anchor:** the M1 → M2 collapse is textbook. $Z^+$ falls from +0.526 to −0.017, and $Z^-$ from +0.208 to +0.154. Raw cumulative FD mixes in a mechanical duration component; M2 is the “after controlling for duration” association, and every later extension has to protect or challenge it.

**One-line intuition:** when the fixing shows the RMB stronger than the model (a negative cumulative deviation), institutions lean toward revising upward (expecting a weaker RMB). That is the main result.

---

## 2. The null: if FD were just iid noise

### 2.1 Daily FD and the cumulative deviation

Let daily FD be $d_t$. An institution revises on day $t$, $L$ days after its last revision, with $m=L-1$ daily residuals in between:

$$Z=\sum_{\tau=t-m}^{t-1}d_\tau$$

If $d_t$ is iid normal noise with mean 0 and standard deviation $\theta$, then:

$$Z\sim N(0,m\theta^2)$$

**Intuition:** if each day is just independent noise, the cumulative deviation behaves like a random walk; the $m$-day cumulative fluctuation is $\sqrt m\theta$.

### 2.2 The 95% noise band

The two-sided 95% band is:

$$|Z|>1.96\sqrt m\,\theta$$

If a row's $|Z|$ exceeds this band, we reject the **joint** null that daily FD is zero-mean iid normal noise at the 5% level.

Being beyond 1.96 standard deviations means “this is rare under zero-mean iid normal noise” (1.645 for one-sided 5%). But that is only the statistical rejection region. Being outside can also come from negative drift, fat tails, volatility clustering, or the CPR model simply being off. To lean toward a policy-signal interpretation, one still needs priors and an alternative hypothesis. A single row outside the band is not very informative either; what matters is overall coverage — with 232,178 rows, about 11.6k would sit outside at the nominal 5% level anyway, so only a coverage rate clearly below 95% indicates systematic deviation.

### 2.3 Two implementation details

- The band is a **researcher-constructed** testing device; the institution's true behavioral threshold is unknown, so later we treat bandwidth as a sensitivity parameter.
- The revision timing $L$ is endogenous (institutions may revise when deviations are large); coverage is computed on **all rows**, so we do not see only the “already revised” subsample.

---

## 3. Testing the data: not iid

### 3.1 A negative mean (drift)

The daily FD mean in the sample is $\mu=-0.696$ bp/day ($t\approx-3.9$), significantly negative. So the center of the cumulative deviation is not 0 but:

$$E[Z]=\mu m$$

A nonzero mean is a location issue; iid is about the shape and dependence of the distribution. It moves the center of the cumulative deviation from 0 to $\mu m$. Whether to put that center into the band is a modeling choice; the next section explains our choice.

### 3.2 Positive autocorrelation (variance inflation)

ACF(1)=0.307 and it decays slowly: 0.31, 0.26, 0.21, 0.16, 0.14, 0.13 (lags 1–6). Positive autocorrelation means the variance of the cumulative sum is larger than $m\theta^2$ itself.

Using a Bartlett LRV (B=21):

$$LRV=3.53\,\theta^2 \quad\Rightarrow\quad \sigma_{LR}=\sqrt{3.53}\,\theta=1.88\,\theta=11.70\text{ bp}$$

**Intuition:** if FD is high today, it is likely high tomorrow; the cumulative fluctuation is larger than under independence, so the band must be wider — the sd of the cumulative sum is 1.88 times the iid $\sqrt m\theta$.

If we only used an AR(1) approximation, ACF(1)=0.31 would imply an sd inflation of about 1.37. FD's ACF decays slowly, and the Bartlett LRV weights the whole autocovariance function, giving a long-run sd inflation of 1.88. That is why looking only at lag 1 is not enough.

### 3.3 Fat tails and volatility clustering

Skewness −1.30, excess kurtosis 6.49; Ljung–Box (levels), Ljung–Box (squared), ARCH–LM, runs, and a first-half vs second-half KS test all reject iid.

So the iid band has only 80.8% actual coverage. This is a rejection of the **joint null** (zero mean + iid + normality + correct model), not just of “iid” alone.

---

## 4. The corrected band: a symmetric LRV band

### 4.1 The negative mean produces a downward drift

The daily FD mean is $\mu=-0.696$ bp/day ($t\approx-3.9$), so it is indeed negative; the cumulative path naturally inherits a downward drift, larger for longer windows:

$$E[Z]=\mu m$$

### 4.2 Why we use no drift

We still use a symmetric, no-drift band, for two reasons.

First, the negative mean could be CPR model bias or a feature of the 2017–2021 sample; it is not necessarily the institution's own threshold center. Forcing it into the threshold would treat our model error as a behavioral parameter.

Second, the symmetric band has bounds $\pm c$, so the two sides are clean and comparable. If the center becomes $\mu m$, the thresholds become $\mu m+c$ and $\mu m-c$; the two sides are no longer aligned, and any cross-side slope comparison would be contaminated by the asymmetric threshold.

### 4.3 The symmetric LRV band

So the rest of the document uses only the symmetric LRV band — the version that corrects variance but not drift:

$$c_{bp}=1.96\,\sigma_{LR}\sqrt m$$

If $Z$ is in 100bp units:

$$c=0.229232\sqrt m$$

The band is $\pm c$ (centered at 0). Actual coverage is **93.8%**, with **264** outside revisions. $W$ and $X$ are both defined with this $c$ (see §5).

---

## 5. From “did it cross?” to “by how much?” (kink)

### 5.1 Why a 0/1 crossing indicator is not enough

A 0/1 indicator for “crossed or not” throws away too much information: just crossing and being far outside are not the same thing. Outside observations are already scarce (about 6% of rows, 264 revisions), so a 0/1 dummy will produce noisy or biased coefficients. On top of that, the threshold is itself estimated, and the response differs by duration $L$. So 0/1 can serve as an event marker, but the main regression has to keep “how far beyond” — the kink.

### 5.2 Splitting “how much” into two pieces

In M2, cumulative FD is split only into $Z^+$ and $Z^-$, one term per direction. The kink module then splits each direction at $c$ into a within-band part $W$ and a beyond-band part $X$.

In plain terms: $W$ records “how far inside the band,” capped at $c$; $X$ records “how far beyond the band,” and is 0 if the observation does not cross. Formally:

$$W=\min(Z,c)\quad(\text{within band, capped at }c)$$
$$X=\max(Z-c,0)\quad(\text{beyond band, excess over }c)$$

There is one pair for each side: $W^+,X^+,W^-,X^-$ ($Z,W,X,c$ in the same units; in this project $Z$ is in 100bp, $c=0.229232\sqrt m$). The identity is:

$$W^++X^+=Z^+,\qquad W^-+X^-=Z^-$$

**Numerical example:** $m=63$ ($L=64$) gives $c\approx182$ bp. If $Z^+=250$ bp, then $W^+=182$ bp and $X^+=68$ bp; if $Z^+=100$ bp, then $W^+=100$ bp and $X^+=0$.

**Intuition:** within-band observations are kept to estimate the “within-band slope”; beyond-band observations estimate the “extra beyond-band slope.” No information is thrown away.

### 5.3 Three testable hypotheses

| Test | Null | Question |
|---|---|---|
| Within band | $\beta_1=0$ | Do institutions not react to within-band noise? (the advisor's hypothesis) |
| Beyond band | $\beta_2=0$ | Is there no extra reaction beyond the band? |
| Kink | $\beta_1=\beta_2$ | Is there no kink, i.e., does the model collapse to a straight line? (M2/S1) |

**What a good result looks like** (fixed ex ante): $\beta_1\approx0$, $\beta_2>0$, and S2 close to S3. Conversely, if $\beta_2=0$ or $\beta_1=\beta_2$ cannot be rejected, we cannot claim a threshold.

The three tests in statistical form:

| Test | Statistical null | Current status |
|---|---|---|
| 1. Are $W^\pm$, $X^\pm$ significant? | $\beta_1^\pm=0$, $\beta_2^\pm=0$ | **Done** (within/extra zero) |
| 2. Are $W^+$ vs $W^-$ and $X^+$ vs $X^-$ symmetric? | $\beta_1^+=\beta_1^-$, $\beta_2^+=\beta_2^-$ | **Done for $W$** as a secondary test; $X$ descriptive only ($X^+$ has 481 rows) |
| 3. Do same-side $W$ and $X$ differ, and which is larger? | $\beta_1^+=\beta_2^+$, $\beta_1^-=\beta_2^-$; sign of $\beta_2-\beta_1$ | **Done** (kink test) |

All three tests use Du, Dd, and Dminus; they share the same full sample (the intensive margin $D=1$ is the only subsample).

### 5.4 Why keep all observations

Within-band rows are kept to estimate $\beta_1$; the estimand remains $P(\text{update}\mid\text{state})$, not $P(\text{update}\mid\text{outside})$. Identification of the baseline hazard, FE, and controls also comes from the full sample. The pre-registration explicitly says “do not drop within-band observations.”

---

## 6. Controlling for L: from Lbin to spline

### 6.1 The Lbin ladder

M2 uses eight Lbin bins (seven dummies) to control for duration. They make the **baseline revision rate (baseline hazard)** a step function that jumps at bin boundaries.

Lbin changes the baseline step; the slopes on $Z^+,Z^-$ remain a single full-sample constant. Replacing Lbin with a spline changes the **baseline**, not the slope on $Z$.

A step function is a crude way to control for duration; a smooth spline is more flexible and avoids “boundary jumps.”

### 6.2 Spline in L

- natural cubic spline in $L$ (fixing days);
- internal knots fixed at 10/30/70/150 (not chosen based on results); five basis columns plus a constant;
- $m=L-1$ is used only for the bandwidth $c$; at $L=1$ ($m=0$), $c=0$ and $W=X=0$ (5,287 rows in the project, baseline only, no contribution to the kink slope);
- the spline acts only on the baseline: it makes the baseline revision rate vary smoothly with $L$, while the slope on $Z$ remains constant. If one wants the $Z$ slope to vary with $L$, that is an interaction (S4, see appendix).

### 6.3 Main regression: S3

The main regression is **S3**: put the §5 kink and the §6.2 spline into one equation, with all other controls, FE, and the sample exactly as in M2. For each outcome $Y\in\{Du,Dd,D^-=Du-Dd\}$:

$$
\begin{aligned}
Y_{iTt} = {} & \alpha
+ \beta_1^+ W_{iTt}^+ + \beta_1^- W_{iTt}^-
+ \beta_2^+ X_{iTt}^+ + \beta_2^- X_{iTt}^- \\
& + f(L_{iTt}) + \gamma' C_{iTt}
+ \mu_i + \lambda_{q(t)} + \eta_h + \varepsilon_{iTt}
\end{aligned}
$$

where $W^\pm=\min(Z^\pm,c)$, $X^\pm=\max(Z^\pm-c,0)$, and $c=1.96\sigma_{LR}\sqrt{L-1}$ (in 100bp $Z$ units, $c=0.229232\sqrt m$); $f(L)$ is a natural cubic spline with knots 10/30/70/150; $C$ are the M2 controls; $\mu_i$, $\lambda_{q(t)}$, and $\eta_h$ are company, decision_quarter, and horizon_bin fixed effects; standard errors are clustered by date (CR1, $t(G-1)$).

S0, S1, and S2 are validation checks around S3 (see §7.2); S4 is in the appendix as an exploratory check.

**Pre-registration:** negative side primary, 1.96 primary, S3 primary; all bandwidths reported; no selecting on p-values.

---

## 7. Results

### 7.1 S3 main regression

| Spec | outcome | $W^-$ (within) | $X^-$ (extra beyond) | Two-sided p |
|---|---|---:|---:|---:|
| S3 | Du | 0.000268 (0.23) | **0.003698 (1.94)** | **0.0529** |
| S3 | Dd | −0.000680 (−0.49) | 0.000158 (0.12) | 0.904 |
| S3 | Dminus | 0.000948 (0.56) | 0.003540 (1.57) | 0.117 |

Kink test: S3 Du p=0.208; S3 Dminus p=0.466.

The within-band slope is basically zero (about +0.027pp per 100bp), as expected; the extra beyond-band slope is +0.0037 (about +0.37pp), only marginally significant (two-sided p≈0.053). But the kink test p≈0.21 still cannot reject a straight line. The data are consistent with both “flat inside, steeper outside” and “a single gently upward-sloping line.”

### 7.2 S0–S2 comparison

S0 reproduces M2 exactly; S1 (spline L) keeps $Z^-$ alive (Du 0.00165, t 2.42; Dminus 0.00202, t 2.34), so the result is not an artifact of binning; S2 (bins + kink) gives beyond-band coefficients close to S3 (0.00359 vs 0.00370), so the kink is not a binning artifact either.

### 7.3 Positive side and Dd

$X^+>0$ is only 481 rows (21 dates, a few episodes), too few; descriptive only, no directional conclusion. Dd is insignificant on the negative side; Dd positive-side $X^+$ has p≈.05 and coefficient −0.09, but it is driven by a few episodes, so descriptive only.

### 7.4 Within-side symmetry (secondary)

Both sides of $W$ are already in the same S3 equation, so we directly test whether the within-band slopes are equal:

$$H_0^W:\ \beta_1^+=\beta_1^-$$

Wald test using the S3 clustered covariance; all three outcomes are reported, with Holm-adjusted p.

| outcome | $\Delta W=\beta_1^+-\beta_1^-$ | SE | p | Holm p |
|---|---:|---:|---:|---:|
| Du | −0.00179 | 0.00201 | .374 | .423 |
| Dd | +0.00400 | 0.00320 | .211 | .423 |
| Dminus | −0.00578 | 0.00358 | .107 | .320 |

All three outcomes fail to reject “equal slopes”; the smallest p is .107 and the smallest Holm p is .320. This is only “no clear asymmetry,” not “symmetry holds.” Beyond-band $X$ symmetry is descriptive only: Dd has nominal p=.0498, but $X^+$ has only 481 rows/21 dates and the coefficient is driven by a few episodes; Du p=.878, Dminus p=.158. Too few observations for a formal test; the small-$k$ sensitivity is in the appendix.

---

## 8. Robustness: 1.96 is not special

### 8.1 Bandwidth sensitivity

Change $k$ in $c(k)=k\cdot(\sigma_{LR}/100)\cdot\sqrt m$, rebuild $W/X$, and re-estimate S3 (negative side, Du). The institution's true bandwidth is unknown, so we treat $c$ as a sensitivity parameter and see how the results move with it.

| $k$ | Outside rows (of 232,178) | $\beta_2^-$ | p | Kink test p |
|---:|---:|---:|---:|---:|
| 1.00 | 42,606 (18.35%) | 0.002294 | **0.0237** | 0.315 |
| 1.50 | 22,587 (9.73%) | 0.002607 | 0.0610 | 0.374 |
| **1.96** | **13,895 (5.98%)** | **0.003698** | **0.0526** | **0.208** |
| 2.58 | 9,025 (3.89%) | 0.006277 | 0.0475 | 0.108 |
| 3.00 | 6,287 (2.71%) | 0.009924 | **0.0397** | 0.0689 |

The last column is the kink test: the null is $\beta_1^-=\beta_2^-$ (no kink); a smaller p is more evidence of a kink.

In short, all signs are positive (stable direction); $\beta_2$ rises monotonically with bandwidth (0.0023→0.0099); 1.96 is not special; the p-values at 1.0 and 3.0 are smaller than at 1.96. The data look more like a smooth/convex response.

### 8.2 Multiple testing

48 kink tests, 36 key coefficients, and 15 bandwidth p-values; under Bonferroni (0.05/200≈0.00025) or Holm, no additional significant results.

So the $X^-$ p≈.05 has to be read in the context of “this exercise ran many tests.”

---

## 9. Main conclusions and boundaries

| Main conclusion | Boundary |
|---|---|
| Negative cumulative deviation is positively associated with upward revisions (M2; S3 same sign) | Treating 1.96 as the unique hard threshold |
| Within-band slope≈0; extra beyond-band slope positive (marginal) | Confirming “no response inside the band” (the data only fail to reject it) |
| Within-side slopes do not reject symmetry (secondary) | Reading “cannot reject” as “symmetry holds” |
| 1.96 is not a special threshold; more like a smooth/convex response | No positive-side response (the positive side has only 481 rows) |
| This is a diagnostic/robustness module | This is structural identification or a causal conclusion |

**Final positioning:** M2 remains the main result; this module is a diagnostic/robustness check; the conclusion is suggestive support, not confirmation. More specifications will not create the power that is missing in the first place.

---

## 10. One-paragraph version (for the advisor/paper)

> Using the same M2 sample, controls, fixed effects, and clustering, we replace the linear cumulative term with a piecewise line that has a kink at $1.96\sigma_{LR}\sqrt{L-1}$ (within-band $W$, excess beyond-band $X$), and replace duration $L$ bins with a natural cubic spline (knots 10/30/70/150).
>
> The data reject the iid null; to avoid putting model drift into the threshold and to keep the two sides comparable, we use a symmetric LRV band without drift. S0 reproduces M2 exactly; S1–S3 change L, change C, and change both.
>
> In S3, the within-band slope is close to zero; the extra beyond-band slope is positive but marginal (two-sided p≈.053); the kink test p≈.21 cannot reject linearity; within-side slopes show no clear asymmetry, and the positive side is thin. Overall, this module is a supplementary diagnostic/robustness check; it offers suggestive support, and M2 remains the main result.

---

### Appendix: small-$k$ symmetry sensitivity

Lowering the bandwidth multiplier below 1.96 puts more positive observations into $W^+$ and increases $X^+$ support, but it also changes the threshold and the estimand, so this is a sensitivity check only:

| $k$ | Du p | Dd p | Dminus p | $X^+>0$ rows / dates |
|---:|---:|---:|---:|---:|
| 0.50 | .816 | **.0485** | .0606 | 23,869 / 613 |
| 0.75 | .583 | .0962 | .0775 | 9,679 / 320 |
| 1.00 | .376 | .138 | .0706 | 4,545 / 165 |
| 1.25 | .255 | .190 | .0728 | 2,044 / 56 |
| 1.50 | .242 | .185 | .0680 | 1,299 / 34 |
| 1.96 | .374 | .211 | .107 | 481 / 21 |

The table reports p-values for $H_0^W$. Only Dd at $k=0.5$ is nominally significant (p=.0485); that is 6 $k$ × 3 outcomes = 18 tests, and the Bonferroni threshold is about .0028, so .0485 is not a robust rejection. Nor should one switch $k$ because one $k$ is significant: $k$ changes the bandwidth and the estimand, not just another version of the same test.

At $k=1$, $X^+$ has 4,545 rows/165 days, but the top 5 dates account for 24.6% of the $X^+$ mass; $X$ symmetry p is .52–.92, still descriptive.

### Appendix: S4 exploratory check

S4 splits the kink slopes by duration group (1–15 / 16–42 / 43–105 / 106+) to check L-invariance: Du joint p=0.318, Dminus 0.164, Dd 0.441; no rejection of equal slopes. Only the 43–105 group has an individually significant $X^-$ (0.00974, t 2.04). This is an exploratory specification (four coarse groups plus group dummies, not the pre-registered kink×8 Lbin), and the main text does not rely on it.

---

## Appendix. Extensive C-kink with the consensus-weight adjustment

*Corresponds to §§7–9 above · $c=0.4221$ · full-sample LPM · 1,216 fixing dates*

This appendix repeats the same S0–S3 menu, the within-band symmetry tests, and the bandwidth sensitivity, in the order of §§7–9. The revision direction and the lagged-level control use the consensus-weight-adjusted forecast, $b=(f-cF)/(1-c)$, with $c=0.4221$. Du is a cleaned upward revision, Dd is a cleaned downward revision, and Dminus $=Du-Dd$. A raw upward revision that becomes a cleaned downward revision is coded as downward, and the reverse is coded as upward. Rows that flip stay in the full sample.

The band, the spline knots (10/30/70/150), the fixed effects, and date clustering are unchanged. The band remains the symmetric LRV band from the main text; it is not re-estimated from the cleaned forecasts. The analysis sample has 231,446 rows. Of the 232,178 rows in the main text, 732 have no cleaned prior and are out of this appendix. There are 1,746 cleaned upward revisions and 2,640 cleaned downward revisions. Direction changes on 260 revisions: 95 from up to down, and 165 from down to up. S0 matches the saved cleaned linear extensive M2, with a maximum absolute coefficient difference of $2.4\times10^{-15}$. These coefficients are probabilities and are not rescaled by $1/(1-c)$.

### 7. Results

#### 7.1 S3 main regression

| Spec | outcome | $W^-$ (within) | $X^-$ (extra beyond) | Two-sided p |
|---|---|---:|---:|---:|
| S3 | Du | 0.000215 (0.19) | 0.001963 (1.15) | 0.252 |
| S3 | Dd | −0.000759 (−0.54) | 0.001661 (1.09) | 0.276 |
| S3 | Dminus | 0.000974 (0.57) | 0.000302 (0.14) | 0.889 |

Kink test: S3 Du p=0.494; S3 Dminus p=0.847.

The within-band slope is close to zero (about +0.021pp per 100bp, t=0.19). The extra beyond-band slope is positive, about +0.20pp per 100bp (t=1.15, two-sided p=0.252). The kink test p=0.494, so a straight line still stands. The cleaned linear benchmark itself is S0's $Z^-=0.000884$ (t=1.62). The beyond-band term does not return to the marginal two-sided p≈0.05 in the main text.

#### 7.2 S0–S2 comparison

S0 reproduces the cleaned linear extensive M2, not the raw M2 in the main text. After S1 replaces the duration bins with the spline, Du on $Z^-$ is 0.000915 (t=1.44) and Dminus on $Z^-$ is 0.000744 (t=0.88). The negative-side linear term does not remain significant. S2 keeps the duration bins and adds only the kink: Du's beyond-band coefficient is 0.001821, against 0.001963 in S3. The two are close, so the kink split is not an artifact of replacing the bins with the spline.

#### 7.3 Positive side and Dd

$X^+>0$ has 470 rows and 21 dates. The top five dates account for 57.9% of the $X^+$ mass. The positive side is descriptive only, with no directional conclusion. Dd is insignificant on both negative-side pieces: within-band t=−0.54, beyond-band t=1.09. Dd's positive-side $X^+$ is −0.121 (t=−4.15, p=$3.61\times10^{-5}$). That coefficient is statistically sharp, and it is still carried by those few dates. This appendix does not treat it as a positive-side threshold.

#### 7.4 Within-band symmetry (secondary)

Both sides of $W$ are in the same S3 equation. The null is equal within-band slopes, $\beta_1^+=\beta_1^-$. The Wald test uses the S3 clustered covariance. All three outcomes are reported, with Holm-adjusted p-values.

| outcome | $\Delta W=\beta_1^+-\beta_1^-$ | SE | p | Holm p |
|---|---:|---:|---:|---:|
| Du | −0.00074 | 0.00220 | 0.738 | 0.742 |
| Dd | +0.00341 | 0.00313 | 0.276 | 0.742 |
| Dminus | −0.00415 | 0.00359 | 0.247 | 0.742 |

None of the three outcomes rejects equal slopes. The smallest p is 0.247, and every Holm-adjusted p is 0.742. This is only “no clear asymmetry.” Beyond-band $X$ symmetry is descriptive: Dd has a nominal p of $2.43\times10^{-5}$, Du has p=0.638, and Dminus has p=0.024. $X^+$ has only 470 rows / 21 dates, so there is no formal conclusion.

### 8. Robustness: 1.96 is not special

#### 8.1 Bandwidth sensitivity

Replace $k$ in $c(k)=k\cdot(\sigma_{LR}/100)\cdot\sqrt{m}$, rebuild $W/X$, and re-estimate S3. The table is the negative side for the cleaned upward revision. The institution's true band is unknown, so $c$ remains a sensitivity parameter.

| $k$ | Outside rows (of 231,446) | $\beta_2^-$ | p | Kink test p |
|---:|---:|---:|---:|---:|
| 1.00 | 42,399 (18.32%) | 0.001275 | 0.1661 | 0.558 |
| 1.50 | 22,427 (9.69%) | 0.001275 | 0.3115 | 0.715 |
| **1.96** | **13,773 (5.95%)** | **0.001963** | **0.2520** | **0.494** |
| 2.58 | 8,987 (3.88%) | 0.003221 | 0.2480 | 0.376 |
| 3.00 | 6,273 (2.71%) | 0.004856 | 0.2522 | 0.332 |

The last column is the kink test. The null is $\beta_1^-=\beta_2^-$. All five $\beta_2^-$ estimates are positive, and they rise from 0.0013 to 0.0049. The five p-values lie between 0.1661 and 0.3115; none is below 0.05. The p-value at $k=1.96$ is 0.2520. It is not a special point in this grid, and it is not a rejection. All five kink-test p-values are above 0.33.

#### 8.2 Multiple testing

The menu matches the main text: 48 kink tests, 36 key coefficients, and 15 bandwidth p-values. Bonferroni is still read at $0.05/200\approx0.00025$. The negative-side extra-slope p-values are all above 0.17, as are the five bandwidth p-values. Those results do not clear this bar.

After Holm adjustment of the 48 kink tests, the six p-values below 0.05 are all positive-side extra-slope tests for Dd. The smallest is S2 `pos_extra_zero` (p=$8.31\times10^{-6}$, Holm $3.99\times10^{-4}$). They are the coefficient in §7.3, identified from 470 rows and 21 dates. Multiple testing does not remove that coefficient, and it does not turn it into a positive-side threshold.

### 9. Main conclusions and boundaries

| Main conclusion | Boundary |
|---|---|
| After cleaning, negative cumulative deviation and the upward-revision probability still have the same sign. S0's $Z^-$ is 0.000884 (t=1.62); S3's extra beyond-band term is 0.001963 (t=1.15) | Treating 1.96 as the unique hard threshold, or reading the weaker association as a rejection of raw M2 |
| Within-band slope close to 0. Extra beyond-band slope positive, two-sided p=0.252. Kink test p=0.494 | Reading “fail to reject a zero within-band slope” as “no response inside the band,” or reading p=0.25 as marginal significance |
| Within-band slopes do not reject equality. Smallest p=0.247; Holm-adjusted p=0.742 | Reading “fail to reject” as “symmetry holds” |
| $\beta_2^-$ is positive at all five bandwidths, with p-values from 0.166 to 0.311; 1.96 is not special | Reading Dd's sharp positive-side $X^+$ as a positive-side threshold. That side has 470 rows and 21 dates, and the top five dates hold 57.9% of the mass |
| This appendix rechecks the main-text diagnostic on cleaned revision directions | Reading this appendix as structural identification or a causal conclusion |

**Final positioning:** Raw M2 remains the main extensive-margin result. After cleaning, the negative-side kink test does not reject a straight line, and the beyond-band slope does not return to the marginal significance in the main text. The positive-side downward extra coefficient is still carried by a few dates, and this appendix draws no directional conclusion from it.
