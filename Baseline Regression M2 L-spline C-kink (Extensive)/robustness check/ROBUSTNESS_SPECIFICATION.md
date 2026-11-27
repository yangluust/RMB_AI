# Robustness checks: band-width sensitivity and model-free binned profile

Purpose: test whether the negative-side "deadband" pattern is sensitive to the **definition of the noise band** (check 1) and whether it is visible **without a parametric kink regression** (check 3). These are pre-specified checks; they are not a search for the band that gives the smallest p-value.

## Fixed design

- Main spec: **S3** (L-spline + kink C), same controls/FE/sample as the main module.
- Outcomes: `Du`, `Dd`, `Dminus`.
- Primary side: **negative**. Positive side is appendix/descriptive (only 481 rows, 21 dates, two episodes).
- Inference: date-clustered CR1 for regressions; date-clustered mean SE for the binned profile.
- Sample fixed at the M2 analysis sample: 232,178 rows / 1,216 dates; no sample selection by band.

## Check 1: band-width sensitivity curve

Pre-specified multipliers:

\[
1.0,\ 1.5,\ 1.96,\ 2.58,\ 3.0
\]

For each multiplier \(m\), the knot is

\[
c(m)=m\cdot\frac{\hat\sigma_{LR}}{100}\cdot\sqrt{L-1}.
\]

For each \(m\), rebuild \(W^+,X^+,W^-,X^-\), estimate S3, and report:

- \(\beta_1^-\) (within-band slope), \(\beta_2^-\) (extra beyond-band slope), 95% CI;
- \(\beta_1^-=\beta_2^-\) equality p;
- share of observations with \(X^->0\) and \(X^+>0\);
- N and dates.

**Interpretation rule:**

- If 1.96 is the true threshold, the contrast should be strongest near 1.96; moving away should **attenuate** the kink because noise/signal is misclassified.
- If only one narrow band is significant, that is **not** robustness; it is threshold sensitivity and must be reported as such.
- All five bands are reported; no selection.

## Check 3: model-free binned profile

Bin observations by the ratio of absolute deviation to the **primary 1.96 band**:

\[
r^-=\frac{Z^-}{c(1.96)},\qquad r^+=\frac{Z^+}{c(1.96)}.
\]

Pre-specified bins:

\[
[0,0.5),\ [0.5,1),\ [1,1.5),\ [1.5,2),\ [2,3),\ [3,\infty).
\]

For each side/outcome/bin, report N, dates, mean revision rate, and date-clustered 95% CI. No controls/FE; this is a descriptive profile, not a causal estimate.

**Expected pattern if the story is right:** flat inside \(r<1\), rising for \(r>1\), especially on the negative side. If the profile is smooth/monotone with no visible break, the data are also consistent with a linear/no-threshold response.

## What would count as support

- Negative-side \(\beta_2^- > 0\) and stable in sign across the pre-specified bands;
- Within-band slope near zero, with a CI that excludes economically large positive values;
- Binned profile visibly flat inside and rising outside;
- 1.96 not dominated by a single artificial band.

## What would count against

- \(\beta_2^-\) flips sign across bands;
- Only one narrow band produces a positive estimate;
- Binned profile is smooth/monotone with no break;
- Positive side drives the result (it must not; positive side is appendix).

## Limitations

- Fixed sample; daily FD ends in 2021, so power cannot be increased by extending the sample.
- Band-width sensitivity changes the definition of "inside/outside"; it is a sensitivity exercise, not a power fix.
- The binned profile is unadjusted; it is descriptive, not a substitute for the regression.
