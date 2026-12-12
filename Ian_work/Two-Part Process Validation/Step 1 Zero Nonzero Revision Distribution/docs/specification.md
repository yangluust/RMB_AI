# Step 1 specification: zero/nonzero revision distribution

The observation grain is one fixing date × institution × forecast target, using the active behavior fixed-effects panel. `revision_event` is a numerical change from the previous forecast. An updated record with exactly the same forecast value is a non-revision. A first report has no prior forecast and is undefined; it is excluded from the valid-prior denominator rather than treated as zero.

For a valid prior forecast, `revision_level = current forecast - previous forecast` and `revision_bp = 10,000 × (log current forecast - log previous forecast)`. The main descriptive size statistics use absolute `revision_bp`. The source panel remains immutable. At the panel start, prior forecasts are recovered from the canonical event history built from the immutable source CSVs; this is an analysis-layer audit output.

Source calendar events are mapped to the first observed fixing date on or after the event date. Multiple events mapped to one fixing date are reconciled using the net change between the previous and current values. Intraday ordering cannot be identified because the source files contain dates rather than timestamps.

The report has four independent views: full panel, quarter of current observation date, horizon bin `ceil(horizon_fixing_days / 21)`, and institution. The baseline-window view is a comparison only and does not imply the later regression complete-case sample.
