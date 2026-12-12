# Current daily FD ownership

Documentation checked 2026-10-17. The selection adopted on 2026-10-15 is authoritative.

The only active daily source is `output/daily_fd_primary.csv`, relative to this preset.
Its key is `fixing_date`; values are log residuals and log basis points, where one log unit equals 10,000 log basis points.
`config/daily_fd_version_selection.json` records its path and SHA-256 content identity.
The `interpolated` entry is a compatibility alias of this same file, not a second version.

The registry and saved results record 1,250 available dates, 28 short-segment fills,
18 interpolated dates and one remaining gap. Keep origin flags, anchors and information dates.
These are retrospective observations, not a real-time policy surprise.

The three cumulative views are `Cumulative FD Variants/output/net/`,
`daily_absolute/` and `daily_absolute_intensity/`. The last divides the daily-absolute
sum by expected fixing days in a complete positive-length interval. Missing or incomplete
intervals are not zero-filled or divided by observed days.

Current cumulative construction is `code/build_primary_fd.py`, followed by
`code/verify_primary_fd.py`, using the module's recorded Python environment.
These read the adopted daily file; they do not refit its daily model.
See [primary specification](primary_fd_specification.md) and
[project handoff](../../docs/fd_primary_consolidation_handoff.md).

Earlier gap-preserving, warm-up-only, interpolation and short-segment stages are under
`appendix/retired_versions/`. The relocation registry preserves their original identities.
Their files and old regression inputs remain historical evidence. Do not run
`code/manage_daily_fd_version.py --apply`, the strict pipeline main, or archived main
entry points to restore retired active versions. The previous 1,204-date primary and
separate interpolation-supplement policy are superseded.
