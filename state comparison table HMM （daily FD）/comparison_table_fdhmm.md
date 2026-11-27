# HMM on daily fixing deviation (FD): policy-stress state comparison

Prior FD-HMM work is transferred to `prior_work/`. This folder reruns the same five outcomes as the other state tables.

## Model

2-state HMM on daily FD, AR(1), state-specific mean+variance, 2017-2021. stress = high-variance regime: sd=9.130 bp, calm sd=2.892 bp; BIC=7312.64, AIC=7276.93, durations=[16.190310850272713, 8.281702201369992], stress prob mean=0.330.

## A. FD-HMM variants (2017-2021)

| Outcome | Variant | high | low | high−low (SE) | N |
|---|---|---:|---:|---:|---:|
| Revision Frequency | FD-HMM lagged filtered p>0.5 (main) | 1.92 | 1.85 | 0.08 (0.15) | 251954 |
| Revision Frequency | FD-HMM lagged filtered top30% | 1.92 | 1.85 | 0.07 (0.14) | 251954 |
| Revision Frequency | FD-HMM smoothed p>0.5 | 1.92 | 1.84 | 0.08 (0.14) | 252184 |
| Revision Size | FD-HMM lagged filtered p>0.5 (main) | 229.8 | 203.2 | 26.6 (13.6) | 4709 |
| Revision Size | FD-HMM lagged filtered top30% | 230.1 | 203.0 | 27.1 (13.5) | 4709 |
| Revision Size | FD-HMM smoothed p>0.5 | 226.1 | 204.1 | 21.9 (12.6) | 4717 |
| Forecast Accuracy | FD-HMM lagged filtered p>0.5 (main) | 524.5 | 528.6 | -4.1 (8.2) | 235312 |
| Forecast Accuracy | FD-HMM lagged filtered top30% | 526.1 | 527.8 | -1.8 (8.2) | 235312 |
| Forecast Accuracy | FD-HMM smoothed p>0.5 | 526.3 | 527.9 | -1.6 (8.0) | 235542 |
| Forecast Disagreement | FD-HMM lagged filtered p>0.5 (main) | 311.7 | 282.9 | 28.7 (3.2) | 4627 |
| Forecast Disagreement | FD-HMM lagged filtered top30% | 311.2 | 282.9 | 28.3 (3.2) | 4627 |
| Forecast Disagreement | FD-HMM smoothed p>0.5 | 314.1 | 280.7 | 33.4 (3.0) | 4631 |
| Consensus Alignment | FD-HMM lagged filtered p>0.5 (main) | 0.0015 | 0.0018 | -0.0003 (0.0003) | 251954 |
| Consensus Alignment | FD-HMM lagged filtered top30% | 0.0015 | 0.0018 | -0.0003 (0.0003) | 251954 |
| Consensus Alignment | FD-HMM smoothed p>0.5 | 0.0013 | 0.0019 | -0.0006 (0.0002) | 252184 |

## B. Four-state comparison on common 2017-2021 sample

| Outcome | Quarterly vol | Lag-20 vol | HMM market vol (daily) | HMM market vol (quarterly) | FD-HMM (main) |
|---|---:|---:|---:|---:|---:|
| Revision Frequency | 0.04 (0.13) | 0.09 (0.13) | 0.23 (0.15) | -0.06 (0.13) | 0.08 (0.15) |
| Revision Size | 79.4 (12.4) | 84.3 (13.0) | 56.8 (13.0) | 67.9 (12.9) | 26.6 (13.6) |
| Forecast Accuracy | -75.5 (6.9) | -46.0 (6.7) | -12.3 (7.3) | -33.7 (7.4) | -4.1 (8.2) |
| Forecast Disagreement | 55.7 (2.6) | 44.2 (3.0) | 14.9 (3.1) | 44.5 (2.8) | 28.7 (3.2) |
| Consensus Alignment | -0.0006 (0.0002) | -0.0009 (0.0002) | 0.0000 (0.0003) | -0.0009 (0.0002) | -0.0003 (0.0003) |

Notes: FD-HMM main state uses lagged filtered P(stress)>0.5; top30% and smoothed are robustness. Stress = high-variance/low-mean FD regime (policy deviation). Common sample is 2017-2021 because daily FD starts in 2017. Descriptive associations only; FD-HMM is not a market-volatility state.
