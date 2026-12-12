# Cleaned M2 intensive: results

Generated 2026-11-20. \(c=0.4221\) fixed; controls included; date-clustered
CR1, \(t(G-1)\). Raw intensive replication matches the stored intensive
results exactly.

## 1. Sample

| Item | N |
|---|---:|
| M2 base rows | 232,178 |
| D=1 revisions | 4,398 |
| cleaned prior available | 231,446 |
| D=1 cleaned revision available | 4,386 |
| cleaned zero | 0 |
| direction changed | 260 (95 up→down, 165 down→up) |
| raw up/down, cleaned sample | 1,676 / 2,710 |
| cleaned up/down | 1,746 / 2,640 |

Raw revision reconciliation: max absolute difference \(2.3\times10^{-13}\) bp
over 4,387 matched revisions. D=0 artificial cleaned revisions: 0.

## 2. Intensive: raw vs cleaned

| Model | Outcome | N | \(Z^+\) | t | \(Z^-\) | t |
|---|---|---:|---:|---:|---:|---:|
| raw full | signed \(Y\) | 4,398 | −49.077 | −2.02 | 18.885 | 2.20 |
| raw same | signed \(Y\) | 4,386 | −47.859 | −1.96 | 19.367 | 2.28 |
| cleaned | signed \(Y^{clean}\) | 4,386 | −72.324 | −1.71 | −9.897 | −0.63 |
| raw same | \(|Y|\) | 4,386 | 5.730 | 0.25 | 12.330 | 1.52 |
| cleaned | \(|Y^{clean}|\) | 4,386 | −12.870 | −0.35 | 18.165 | 1.22 |

## 3. Cleaned outcome + cleaned sign reclassification

| Direction group | N | \(Z^+\) | t | \(Z^-\) | t |
|---|---:|---:|---:|---:|---:|
| cleaned up | 1,746 | −67.874 | −1.24 | 12.239 | 0.46 |
| cleaned down | 2,640 | 49.595 | 1.27 | 17.660 | 1.40 |

Neither group is significant at 5%.

## 4. Decomposition

| Model | Outcome | Direction group | N | \(Z^+\) | t | \(Z^-\) | t |
|---|---|---|---:|---:|---:|---:|---:|
| raw outcome + cleaned dirs | \(|Y|\) | cleaned up | 1,746 | −38.029 | −1.18 | 34.463 | 2.39 |
| raw outcome + cleaned dirs | \(|Y|\) | cleaned down | 2,640 | 37.556 | 1.65 | −6.762 | −0.92 |
| cleaned outcome + raw dirs | \(|Y^{clean}|\) | raw up | 1,676 | −101.904 | −1.63 | 9.207 | 0.40 |
| cleaned outcome + raw dirs | \(|Y^{clean}|\) | raw down | 2,710 | 44.030 | 1.14 | 29.828 | 2.16 |

## 5. Did the qualitative conclusion change?

The raw result reads as a significant two-sided asymmetry: positive
cumulative FD is associated with more negative revisions
(\(Z^+=-49.08\), \(t=-2.02\)), and negative cumulative FD with more positive
revisions (\(Z^-=18.88\), \(t=2.20\)). Raw absolute size also shows a
significant \(Z^+\) effect in upward revisions
(\(-74.10\), \(t=-1.97\)).

After cleaning:

- the \(Z^+\) sign survives in the cleaned signed model, but weakens to
  \(t=-1.71\); in the cleaned-up absolute model it is \(-67.87\)
  (\(t=-1.24\));
- the \(Z^-\) coefficient flips sign and becomes insignificant
  (\(-9.90\), \(t=-0.63\));
- the cleaned absolute, cleaned-direction models are both insignificant.

So **the original two-sided significant asymmetry does not survive**. A weak
negative \(Z^+\) association remains; the negative-FD side reverses and loses
significance.

The decomposition shows why this is not just one channel:

- reclassification alone (raw outcome, cleaned groups) retains a significant
  positive \(Z^-\) in the cleaned-up group (\(34.46\), \(t=2.39\));
- cleaning alone (cleaned outcome, raw groups) retains a significant positive
  \(Z^-\) in the raw-down group (\(29.83\), \(t=2.16\));
- doing both together makes the effects insignificant.

Both the outcome transformation and the direction reclassification matter.

## 6. Is the coefficient change purely mechanical?

**No.**

A pure scale change would multiply every coefficient by
\(1/(1-c)=1.730\) and leave every t-statistic unchanged. Observed:

| Comparison | Raw | Cleaned | Ratio | Rescaled cleaned |
|---|---:|---:|---:|---:|
| signed \(Z^+\) | −49.08 | −72.32 | 1.47 | −41.80 |
| signed \(Z^-\) | +18.89 | −9.90 | −0.52 | −5.72 |
| abs \(Z^+\) | +5.73 | −12.87 | −2.25 | −7.44 |
| abs \(Z^-\) | +12.33 | +18.17 | 1.47 | +10.50 |

The ratios are not a common 1.73; two signs flip; the t-statistics change
(for example, signed \(Z^-\) from \(2.20\) to \(-0.63\)). After rescaling,
cleaned coefficients are not equal to raw: \(-41.8\) vs \(-49.1\);
\(-5.7\) vs \(+18.9\); \(-7.4\) vs \(+5.7\); \(10.5\) vs \(12.3\).

There is a mechanical component: cleaned coefficients are in cleaned-bp units,
and the cleaned outcome is about 1.5 times as dispersed (raw \(|Y|\) mean
210.3 bp, cleaned 320.1 bp). But the consensus term in
\(\Delta b=(\Delta f-c\Delta F)/(1-c)\), the changed prior control, the 260
direction changes, and the 12 missing revisions all change the covariance
with Z. The result is **partly mechanical amplification, not pure scaling**.

## 7. Extensive

With controls, extensive is not significant: for \(D^u\), raw
\(Z^-=0.00154\) (\(t=2.61\)) is the only marginal coefficient; cleaned prior
gives \(0.00114\) (\(t=1.93\)), cleaned direction gives \(0.00088\)
(\(t=1.62\)). \(D^d\) is insignificant. Details are in `results.json`; no
separate extensive table is reported here.

## 8. Limits

- \(c=0.4221\) is fixed; no first-stage uncertainty is propagated.
- Same-day report timing is unresolved.
- Cleaning mechanically scales the outcome; compare rescaled or standardized
  effects.
- Conditional associations, not causal or structural estimates.
