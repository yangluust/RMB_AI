# HMM market-return volatility state comparison

Order 0 main: BIC=-149.39; high-state sd=0.370%, duration=5.08 days; low-state sd=0.146%, duration=9.50 days.
Order 1 robustness: BIC=-149.08, AR coef=-0.073.

| Outcome | Variant | high | low | high−low (SE) | N |
|---|---|---:|---:|---:|---:|
| Revision Frequency | HMM order0 filtered p>0.5 (main) | 2.10 | 1.84 | 0.26 (0.14) | 306850 |
| Revision Frequency | HMM order0 filtered top30% | 2.09 | 1.83 | 0.26 (0.13) | 306850 |
| Revision Frequency | HMM order0 smoothed p>0.5 | 2.17 | 1.80 | 0.37 (0.14) | 307089 |
| Revision Frequency | HMM order1 filtered p>0.5 | 2.10 | 1.84 | 0.26 (0.15) | 306611 |
| Revision Frequency | HMM order0 quarterly top30% | 1.84 | 1.94 | -0.11 (0.12) | 307089 |
| Revision Size | HMM order0 filtered p>0.5 (main) | 241.3 | 186.4 | 54.8 (11.6) | 5868 |
| Revision Size | HMM order0 filtered top30% | 237.2 | 185.0 | 52.3 (11.0) | 5868 |
| Revision Size | HMM order0 smoothed p>0.5 | 242.3 | 181.8 | 60.5 (10.9) | 5868 |
| Revision Size | HMM order1 filtered p>0.5 | 236.8 | 188.6 | 48.2 (11.8) | 5853 |
| Revision Size | HMM order0 quarterly top30% | 256.5 | 182.1 | 74.4 (12.4) | 5868 |
| Forecast Accuracy | HMM order0 filtered p>0.5 (main) | 506.5 | 500.5 | 6.0 (7.1) | 290322 |
| Forecast Accuracy | HMM order0 filtered top30% | 503.7 | 501.5 | 2.2 (7.0) | 290322 |
| Forecast Accuracy | HMM order0 smoothed p>0.5 | 510.1 | 498.4 | 11.7 (6.9) | 290561 |
| Forecast Accuracy | HMM order1 filtered p>0.5 | 506.7 | 500.6 | 6.1 (7.2) | 290082 |
| Forecast Accuracy | HMM order0 quarterly top30% | 505.9 | 500.4 | 5.5 (7.2) | 290561 |
| Forecast Disagreement | HMM order0 filtered p>0.5 (main) | 299.3 | 282.1 | 17.2 (2.8) | 5566 |
| Forecast Disagreement | HMM order0 filtered top30% | 298.3 | 281.6 | 16.7 (2.7) | 5566 |
| Forecast Disagreement | HMM order0 smoothed p>0.5 | 300.2 | 280.9 | 19.3 (2.7) | 5570 |
| Forecast Disagreement | HMM order1 filtered p>0.5 | 297.9 | 282.8 | 15.0 (2.9) | 5562 |
| Forecast Disagreement | HMM order0 quarterly top30% | 320.7 | 273.0 | 47.6 (2.6) | 5570 |
| Consensus Alignment | HMM order0 filtered p>0.5 (main) | 0.0019 | 0.0016 | 0.0003 (0.0003) | 306850 |
| Consensus Alignment | HMM order0 filtered top30% | 0.0018 | 0.0016 | 0.0002 (0.0003) | 306850 |
| Consensus Alignment | HMM order0 smoothed p>0.5 | 0.0016 | 0.0018 | -0.0002 (0.0003) | 307089 |
| Consensus Alignment | HMM order1 filtered p>0.5 | 0.0019 | 0.0016 | 0.0002 (0.0003) | 306611 |
| Consensus Alignment | HMM order0 quarterly top30% | 0.0012 | 0.0020 | -0.0008 (0.0002) | 307089 |

Notes: high/low are HMM high-variance vs low-variance regime. Main uses lagged filtered p>0.5 (real-time); top30% probability and smoothed are robustness. Order 1 uses a common AR(1) coefficient. Same outcome definitions as the quarterly-volatility comparison. Descriptive associations only.
