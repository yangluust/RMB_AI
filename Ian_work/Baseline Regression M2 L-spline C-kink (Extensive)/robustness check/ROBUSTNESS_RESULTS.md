# Robustness results: band-width sensitivity and binned profile

Date: 2026-11-22. Pre-specified checks; all bands/bins reported; no selection on results.

**Bottom line: the two checks do not justify a unique 1.96 threshold / sharp two-state story.** They support a positive beyond-band association on the negative side, but the pattern looks more like a smoothly increasing (convex) relationship than a single deadband at 1.96. This is a negative robustness result and should be reported as such.

## Check 1: band-width sensitivity (S3, negative side)

For each multiplier \(m\), knot \(c=m\cdot\hat\sigma_{LR}\sqrt{m}/100\). All estimates are S3 (L-spline + kink), same controls/FE/sample.

| m | outside share (X⁻>0) | β₂⁻ Du | p Du | equality p Du | β₂⁻ Dminus | p Dminus | equality p Dminus |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.00 | 18.35% | 0.002294 | **0.0237** | 0.315 | 0.001897 | 0.105 | 0.929 |
| 1.50 | 9.73% | 0.002607 | 0.0610 | 0.374 | 0.002472 | 0.127 | 0.731 |
| **1.96** | **5.98%** | **0.003698** | **0.0526** | **0.208** | **0.003540** | **0.117** | **0.466** |
| 2.58 | 3.89% | 0.006277 | 0.0475 | 0.108 | 0.005803 | 0.109 | 0.269 |
| 3.00 | 2.71% | 0.009924 | **0.0397** | 0.0689 | 0.009425 | 0.0793 | 0.151 |

- **Sign is robust:** β₂⁻ > 0 for all bands, `Du` and `Dminus`.
- **But 1.96 is not special:** β₂⁻ **increases monotonically** with the band (0.0023 → 0.0099) and the equality p **decreases** (0.315 → 0.069). If there were a single kink at 1.96, the beyond slope should be roughly constant for bands ≥ 1.96; it is not. This is more consistent with a **smoothly increasing/convex** relationship.
- **Within-band slope remains near zero** at every band (β₁⁻ between −0.00016 and +0.00045), so the “flat inside” part is stable. The unstable part is the “sharp jump at 1.96” claim.
- `Dd` is null at all bands. Positive side is not used.

## Check 3: model-free binned profile (negative side, `Du`)

Bins of \(Z^-/c(1.96)\); revision rate, date-clustered 95% CI.

| Bin | N | dates | mean revision rate | 95% CI |
|---|---:|---:|---:|---|
| [0, 0.5) | 183,359 | 1,204 | 0.00637 | [0.00560, 0.00714] |
| [0.5, 1) | 29,637 | 646 | **0.01181** | [0.00911, 0.01451] |
| [1, 1.5) | 7,366 | 389 | 0.00855 | [0.00517, 0.01193] |
| [1.5, 2) | 4,453 | 303 | 0.00808 | [0.00318, 0.01299] |
| [2, 3) | 2,073 | 68 | **0.02750** | [0.01557, 0.03943] |
| [3, ∞) | 3 | 1 | 0.00000 | — |

- The raw profile is **not** “flat inside, rising outside”: it rises in [0.5,1), falls in [1,2), then spikes in [2,3).
- The [0.5,1) bin has a higher revision rate than [1,1.5) and [1.5,2); this is not a clean deadband.
- The profile is unadjusted and mixes L/target composition, so it is not a formal test; but as a **model-free descriptive check**, it does **not** visibly support a sharp threshold at 1.96.
- Positive side is sparse and declines with the ratio; appendix only.

## What survives, what does not

**Survives:**

- Negative cumulative deviations are associated with higher revision probability;
- Within-band slope is near zero across band definitions;
- The beyond-band slope is positive in sign across all bands;
- S3 is stable relative to S2 (from the main results).

**Does not survive:**

- A **unique** 1.96 threshold: β₂ grows with the band, equality p improves at wider bands, and 1.96 is not the best-contrasted band;
- A clean **two-state / deadband** interpretation from the raw binned profile: the profile is nonmonotonic.

## Honest interpretation

The data are consistent with **a positive, possibly smoothly increasing, response to large negative cumulative deviations**. They are **not** strong evidence for a discrete switch at \(1.96\sigma\sqrt m\). The “two states” story is a useful **interpretation/motivating frame**, but these robustness checks do not justify claiming it as an established threshold.

Given the fixed sample (daily FD ends 2021), more specifications will not create the missing power. The credible paper statement is:

> “Negative-side cumulative deviations matter, and the within-band response is near zero. The beyond-band slope is positive but not sharply identified; band-width sensitivity and the model-free profile suggest a smooth/convex response rather than a unique 1.96 threshold.”

## Files

- `output/band_sensitivity.csv`
- `output/binned_profile.csv`
- `output/figures/fig_band_sensitivity.png`
- `output/figures/fig_binned_profile.png`
