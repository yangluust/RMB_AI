# Results: Baseline Regression M2 L-spline C-kink (Extensive)

Run: 2026-11-22. Sample: **232,178 rows / 1,216 dates**, 2017-01-04–2021-12-31 (exact M2 sample).  
Inference: date-clustered CR1; FE = company + decision_quarter + horizon_bin; controls = M2 controls.

## 0. Validation: S0 reproduces M2 exactly

- S0 exposure terms: `Zcumplus`, `Zcumminus`, 7 Lbin dummies; same controls/FE/sample.
- Max absolute coefficient difference vs saved M2 results: **0.000e+00** (tolerance 1e-8). **PASS.**
- S0 `Du`: `Zcumplus` −0.000173 (t −0.09), `Zcumminus` **0.001537 (t 2.61)**.
- S0 `Dminus`: `Zcumminus` **0.001495 (t 1.99)**.

## 1. S1: L-spline + linear C

S1 replaces Lbin dummies with a natural cubic spline in L (5 basis columns, fixed knots 10/30/70/150).

| Outcome | Term | S0 M2 | S1 spline | Change |
|---|---|---:|---:|---:|
| Du | Zcumplus | −0.000173 (t −0.09) | −0.000480 (t −0.24) | null → null |
| Du | Zcumminus | **0.001537 (t 2.61)** | **0.001653 (t 2.42)** | +0.000116 |
| Dd | Zcumplus | 0.003910 (t 1.26) | 0.003058 (t 0.97) | −0.000852 |
| Dd | Zcumminus | 0.000042 (t 0.08) | −0.000362 (t −0.62) | null → null |
| Dminus | Zcumplus | −0.004084 (t −1.18) | −0.003538 (t −1.02) | null → null |
| Dminus | Zcumminus | **0.001495 (t 1.99)** | **0.002015 (t 2.34)** | +0.000520 |

**Read:** the negative cumulative coefficient survives a flexible duration baseline; if anything it becomes slightly stronger for `Dminus`. The Lbin baseline is not driving the M2 result.

## 2. S2/S3: kink C, negative side (primary)

Kink at \(c=1.96\hat\sigma_{LR}\sqrt{m}\), \(\hat\sigma_{LR}=11.6955\) bp; `Z` in 100 bp units.

| Spec | Outcome | Wminus (within band) | Xminus (extra beyond band) | Xminus 95% CI | two-sided p |
|---|---|---:|---:|---|---:|
| S2 (Lbin) | **Du** | 0.000279 (t 0.28) | **0.003590 (t 1.88)** | [−0.00014, 0.00732] | **0.0597** |
| S3 (spline) | **Du** | 0.000268 (t 0.23) | **0.003698 (t 1.94)** | [−0.00004, 0.00744] | **0.0529** |
| S2 | Dd | 0.000182 (t 0.15) | −0.000136 (t −0.11) | [−0.00265, 0.00237] | 0.915 |
| S3 | Dd | −0.000680 (t −0.49) | 0.000158 (t 0.12) | [−0.00241, 0.00273] | 0.904 |
| S2 | Dminus | 0.000097 (t 0.07) | 0.003726 (t 1.66) | [−0.00067, 0.00812] | 0.0966 |
| S3 | Dminus | 0.000948 (t 0.56) | 0.003540 (t 1.57) | [−0.00088, 0.00796] | 0.117 |

### Hypothesis tests (negative side, primary)

| Spec | Outcome | H0: within band = 0 | H0: extra beyond = 0 | H0: no kink (β1=β2) |
|---|---|---:|---:|---:|
| S2 | Du | p 0.782 | p 0.060 | p 0.214 |
| S3 | Du | p 0.815 | p 0.053 | p 0.208 |
| S2 | Dminus | p 0.948 | p 0.096 | p 0.284 |
| S3 | Dminus | p 0.577 | p 0.117 | p 0.466 |
| S2/S3 | Dd | null | null | null |

**Read:**

- **Within-band response is essentially zero** on the negative side (`Wminus` ≈ 0, p > 0.5).
- **Beyond-band extra slope is positive but only marginal**: `Du` two-sided p ≈ 0.053–0.060 (one-sided directional p ≈ 0.026–0.030); `Dminus` p ≈ 0.10–0.12; `Dd` is null.
- **The equality test does not reject a linear response** (`β1=β2`, p ≈ 0.21–0.47). So the data are **consistent with** “flat inside, positive outside,” but the kink is **not statistically sharp**; it cannot be distinguished from a linear slope at conventional two-sided levels.
- S3 coefficients are almost identical to S2: **flexible L does not kill the negative-side kink**; it is not an Lbin artifact.

## 3. Positive side (appendix only)

- `X+ > 0` is only **481 / 232,178 rows (0.21%)**, on **21 dates**, **8 targets**, **25 companies**, concentrated in **2017-09-11–19** and **2019-07-18–08-06** (plus a single day 2019-07-09). The positive side is an **episode** phenomenon, not a regular state.
- S2/S3 positive-side `Xplus` coefficients are unstable and economically implausible (e.g., `Dd` Xplus ≈ −0.096, t ≈ −2.0; `Dminus` ≈ +0.094, t ≈ 1.5). These are driven by the two episodes and are **not interpretable as a general positive-side kink**.
- Do **not** conclude “no positive response” from a null positive-side test; the positive side is underpowered.

## 4. Overall conclusion

1. **S0 = M2 exactly** (max diff 0); the pipeline is valid.
2. **Flexible L (S1) does not overturn M2**: negative cumulative deviations remain positively associated with revision probability, and the association is slightly stronger for `Dminus`.
3. **Negative-side kink (S2/S3) is directionally consistent with the professor's hypothesis**: zero within-band slope, positive beyond-band extra slope; stable to flexible L. But it is **only marginal** (two-sided p ≈ 0.05–0.06 for `Du`) and the kink is **not statistically distinguishable from linearity** (p ≈ 0.21).
4. **Positive-side kink is not identified** from two episodes; report as appendix, not a test of symmetry.
5. The honest summary: **suggestive support, not confirmation**. The next step is not more specifications on this sample; it is to improve power/identification for the beyond-band slope (e.g., pooled one-sided negative kink as primary; episode-level analysis for the positive side; alternative band/measurement robustness).

## 5. Files

- `output/results/S0_m2_replication/`, `S1_lspline_only/`, `S2_kinkC_only/`, `S3_both/` — per-spec `results.json`.
- `output/results/coefficients_all.csv` — all coefficients.
- `output/results/key_coefficients.csv` — compact key coefficients.
- `output/results/kink_tests.csv` — Wald tests (`primary=True` = negative side).
- `output/results/s0_validation.json` — exact M2 replication check.
- `output/results/run_metadata.json` — inputs, hashes, sample.
- `output/figures/fig_kink_coefficients.png` — coefficient forest plot (negative primary; positive appendix).
- `output/figures/fig_kink_curve_negative.png` — S3 `Du` negative-side kink curve.

## 6. Robustness update (2026-11-22)

Two pre-specified checks were run in `robustness check/`: (1) band-width sensitivity (1.0/1.5/1.96/2.58/3.0) and (3) a model-free binned profile.

**They do not justify a unique 1.96 threshold / sharp two-state story.** The beyond-band slope is positive across all bands, but it **grows** with the band (0.0023 at 1.0 → 0.0099 at 3.0), and the equality p improves at wider bands; 1.96 is not the best-contrasted threshold. The raw binned profile is nonmonotonic (0.64% → 1.18% → 0.86% → 0.81% → 2.75%), not a clean “flat inside, rising outside.”

What survives: negative cumulative deviations matter; within-band slope is near zero; beyond-band slope is positive in sign. What does not: a discrete switch at exactly 1.96. See `robustness check/ROBUSTNESS_RESULTS.md` for the full negative result.

## 7. S4: L-invariance (negative side, coarse duration groups)

S4 adds group-specific negative-side slopes and **group baseline dummies**:
\[
Y=\sum_g[\beta_{1g}W^-+\beta_{2g}X^-]1\{L\in g\}+\sum_g\delta_g1\{L\in g\}+f_{\text{spline}}(L)+\gamma'X+FE.
\]
Groups: **1–15, 16–42, 43–105, 106+** fixing days. Positive side omitted (X+ is empty above L=42).

| Group | n | X⁻>0 share | Du β₁ | Du β₂ | Dminus β₁ | Dminus β₂ |
|---|---:|---:|---:|---:|---:|---:|
| 1–15 | 77,491 | 3.46% | −0.00204 (t −0.55) | −0.00232 (t −0.31) | −0.00537 (t −1.16) | −0.00068 (t −0.10) |
| 16–42 | 82,256 | 4.64% | 0.00180 (t 0.71) | 0.00540 (t 0.96) | 0.00650 (t 1.78) | 0.00389 (t 0.72) |
| 43–105 | 52,436 | 6.02% | 0.00038 (t 0.24) | **0.00974 (t 2.04)** | 0.00057 (t 0.23) | 0.00810 (t 1.43) |
| 106+ | 19,995 | 21.21% | 0.00068 (t 0.63) | 0.00086 (t 0.53) | 0.00135 (t 0.92) | 0.00125 (t 0.66) |

Equality tests (Du): within slopes p=0.838; extra slopes p=0.180; joint p=0.318; total beyond slopes p=0.126. Dminus joint p=0.164; Dd joint p=0.441.

**Read:** after allowing group-specific baselines, **cannot reject L-invariance**. The only individually significant group is 43–105 (Du β₂=0.0097, t=2.04), but the joint equality test is far from rejection. S4 does **not** sharpen the kink; it says the data are consistent with a common response, with low power to detect heterogeneity.

Important: an earlier S4 run **without group dummies** produced a negative short-L β₁ (t≈−2.3) and rejected equality; adding group dummies removed it. That was an omitted group-level baseline artifact, not duration dependence. The corrected S4 includes group dummies.
