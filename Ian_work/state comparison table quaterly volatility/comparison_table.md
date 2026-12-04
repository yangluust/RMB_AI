# Quarterly FX volatility state comparison (first version)

2-state top-30% cutoff: 27.63 bp; k_high=7 of 24 quarters.
3-state q25/q75: 19.91 / 28.16 bp.

| Outcome | Timing | 2-state high | 2-state low | high−low (SE) | N | 3-state low | 3-state mid | 3-state high | N |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Revision Frequency | real_time | 1.90 | 1.90 | 0.00 (0.12) | 304670 | 1.88 | 1.93 | 1.89 | 304670 |
| Revision Frequency | lag | 1.71 | 1.97 | -0.26 (0.12) | 293707 | 2.12 | 1.91 | 1.67 | 293707 |
| Revision Size | real_time | 251.9 | 175.5 | 76.3 (11.5) | 5785 | 165.3 | 184.0 | 258.4 | 5785 |
| Revision Size | lag | 188.6 | 207.9 | -19.3 (10.6) | 5572 | 183.1 | 212.7 | 200.1 | 5572 |
| Forecast Accuracy | real_time | 472.9 | 519.5 | -46.6 (6.7) | 288135 | 499.4 | 531.2 | 475.8 | 288135 |
| Forecast Accuracy | lag | 476.8 | 521.2 | -44.4 (7.6) | 277157 | 544.1 | 501.0 | 492.2 | 277157 |
| Forecast Disagreement | real_time | 323.5 | 267.6 | 55.9 (2.4) | 5530 | 257.2 | 278.4 | 326.0 | 5530 |
| Forecast Disagreement | lag | 309.4 | 276.8 | 32.7 (2.7) | 5349 | 256.2 | 284.6 | 316.1 | 5349 |
| Consensus Alignment | real_time | 0.0015 | 0.0019 | -0.0004 (0.0002) | 304670 | 0.0020 | 0.0018 | 0.0014 | 304670 |
| Consensus Alignment | lag | 0.0016 | 0.0018 | -0.0001 (0.0002) | 293707 | 0.0022 | 0.0016 | 0.0015 | 293707 |

### Lag-20 volatility 2-state (quarter-level benchmark)

| Outcome | high | low | high−low (SE) | N |
|---|---:|---:|---:|---:|
| Revision Frequency | 1.93 | 1.90 | 0.03 (0.13) | 307089 |
| Revision Size | 265.7 | 176.7 | 88.9 (12.6) | 5868 |
| Forecast Accuracy | 498.0 | 503.9 | -5.9 (6.2) | 290561 |
| Forecast Disagreement | 320.2 | 272.9 | 47.3 (2.9) | 5570 |
| Consensus Alignment | 0.0012 | 0.0020 | -0.0008 (0.0002) | 307089 |

State overlap: quarter-vol high 7 quarters, lag-20 high 7 quarters, overlap 6; quarter correlation = 0.940.
lag-20 2-state cutoff = 28.22 bp (quarter-mean lag-20 vol); k_high = 7 of 24.

Notes: Frequency = revision probability; Size = mean abs revision (bp); Accuracy = RMSE (bp); Disagreement = mean cross-sectional SD (bp); Consensus = slope of downward revision on g_100bp. Real-time state uses current-quarter-to-date volatility (min 10 daily returns, else lag). Lag state uses previous quarter's full-quarter label. Thresholds are full-sample; descriptive associations only, no causal interpretation.
