# Three primary-FD cumulative views

- Read ../AGENTS.md and ../docs/primary_fd_specification.md. The only daily source is ../output/daily_fd_primary.csv.
- output/ contains only three cumulative panel directories: net, daily_absolute and daily_absolute_intensity. Each panel has key=date/company/target_id; interval_id refers to the shared interval ledger.
- Daily Absolute Intensity is sum(abs(daily FD))/interval_expected_days. Keep zero-length/missing/incomplete intensity undefined; never divide by observed days.
- Current build: python ../code/build_primary_fd.py; verify: python ../code/verify_primary_fd.py. Compatibility commands in code/ forward to the same single implementation and cannot recreate former variants.
- All former four-variant and duration-normalized exports/recipes are under ../appendix/retired_versions/Cumulative FD Variants/. They are archival evidence. Do not edit them or run historical main entry points.
- Preserve reset, horizon, packaged revision definition, prior in-sample/interpolation information dates, and all nonrevision rows. No daily-model or forecast-behavior regression estimation is authorized by this construction.
