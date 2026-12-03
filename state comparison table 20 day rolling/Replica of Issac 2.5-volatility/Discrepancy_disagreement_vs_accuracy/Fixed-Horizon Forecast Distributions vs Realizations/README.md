# Fixed-horizon forecast distributions vs realizations

The figure covers 22 targets from 2016-09-30 to 2021-12-31. Each target is observed exactly 126 fixing days in advance, with 51-69 institutions per target (median 57). All 1,283 institution forecasts are plotted.

![Fixed-horizon forecast distributions](fixed_horizon_forecasts_vs_realizations.png)

Blue boxes cover the middle 50% of forecasts; the dark line is the median. Faint dots show every institution, including observations outside the whiskers. Red short lines show realized target fixings. Horizontal point stacking only avoids overlap. Both rows share a vertical scale.

A compact box can lie far from the red realization: agreement across institutions can coexist with shared forecast error. The figure is descriptive; it does not test correlation, causality or independent sample size. The median differs from the geometric-mean center in the earlier three-case figure.

## Coverage

Every target meeting the specified timing, forecast and realization conditions is included. No trimming, same-day revision or volatility filter is imposed. Targets outside the active realization window are excluded. Nominal quarter-end labels can differ from actual fixing dates. See output/target_summary.csv for the exact date mapping.

## Target counts

| Target | Observation date | Actual fixing date | Institutions |
|---|---|---|---:|
| 2016-09-30 | 2016-03-30 | 2016-09-30 | 60 |
| 2016-12-31 | 2016-06-28 | 2016-12-30 | 68 |
| 2017-03-31 | 2016-09-21 | 2017-03-31 | 57 |
| 2017-06-30 | 2016-12-21 | 2017-06-30 | 57 |
| 2017-09-30 | 2017-03-30 | 2017-09-29 | 60 |
| 2017-12-31 | 2017-06-29 | 2017-12-29 | 69 |
| 2018-03-31 | 2017-09-20 | 2018-03-30 | 62 |
| 2018-06-30 | 2017-12-20 | 2018-06-29 | 63 |
| 2018-09-30 | 2018-03-28 | 2018-09-28 | 62 |
| 2018-12-31 | 2018-06-27 | 2018-12-28 | 63 |
| 2019-03-31 | 2018-09-17 | 2019-03-29 | 52 |
| 2019-06-30 | 2018-12-18 | 2019-06-28 | 54 |
| 2019-09-30 | 2019-03-28 | 2019-09-30 | 51 |
| 2019-12-31 | 2019-06-28 | 2019-12-31 | 67 |
| 2020-03-31 | 2019-09-19 | 2020-03-31 | 54 |
| 2020-06-30 | 2019-12-18 | 2020-06-30 | 53 |
| 2020-09-30 | 2020-03-30 | 2020-09-30 | 57 |
| 2020-12-31 | 2020-06-30 | 2020-12-31 | 62 |
| 2021-03-31 | 2020-09-18 | 2021-03-31 | 52 |
| 2021-06-30 | 2020-12-21 | 2021-06-30 | 51 |
| 2021-09-30 | 2021-03-29 | 2021-09-30 | 52 |
| 2021-12-31 | 2021-06-29 | 2021-12-31 | 57 |

## Rebuild

From this module, run:

```sh
/usr/local/bin/python3.13 -B code/build_figure.py --config config/figure.json
/usr/local/bin/python3.13 -B code/verify_figure.py
```

Inputs are protected processed active-project panels, not an upstream reconstruction. Actual settings, input/code hashes, environment and figure hashes are in output/run_metadata.json. Independent numeric checks and actual visual review are recorded separately. No root Git repository or resolved environment lock is available.
