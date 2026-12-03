# Fixed-horizon support check handoff

Status: support check executed on 2026-10-16. The subsequent authorized plotting implementation lives separately in Fixed-Horizon Forecast Distributions vs Realizations/; see its docs/handoff.md and output/visual_review.json for current implementation and visual status.

Exact remaining horizon: 126 fixing days. There are 22 targets from 2016-09-30 to 2021-12-31, each with 51–69 institutions (median 57). These are sufficient for descriptive forecast-distribution boxplots; this is not an assessment of statistical power.

Authority: output/fixed_horizon_support_h126.csv and output/fixed_horizon_support_h126.json. The JSON saves effective settings, input hashes, executed audit source, environment, actual-data profiles and validation checks.

Counts use current forecasts at the exact horizon, one observation date per target, unique institutions, and available active-panel target realizations. No volatility or inherited-forecast restriction was imposed. All usable row keys also match the previous validated common-observation sample. The canonical fact snapshot independently matches selected forecasts; fixing-index timing and unchanged inputs were checked.

2022-03-31 and 2022-06-30 have forecasts at this horizon but lack realizations within current active-panel coverage. The first two 2016 targets and final two 2022 targets have no observation at the exact horizon within panel coverage. No outside-panel values were imported.

The user subsequently created Fixed-Horizon Forecast Distributions vs Realizations/ and authorized plotting there. This original support check and its numerical records remain unchanged; the child module owns the new figure and reproduction recipe. Existing parent figures, estimation code and scientific outputs remain protected.
