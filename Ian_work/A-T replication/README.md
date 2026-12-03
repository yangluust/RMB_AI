# A-T replication (advisor extensive check, 2026-11-16)

Frozen for provenance. Part of the thinking chain; **not** part of the current
baseline. Located at top level as a sibling of `Baseline Regression 21d rolling/`.

Contents are unchanged from the 2026-11-16 run:

- `output/at_extensive/` — daily A-T panel, results, coefficients, verification
- `code/at_extensive/` — build and independent verification scripts

Original locations before the 2026-11-17 move:

- `output/at_extensive/` -> `A-T replication/output/at_extensive/`
- `code/at_extensive/` -> `A-T replication/code/at_extensive/`

Why it is not in the baseline: within a dev-sign subsample A-T equals
+/- (Du-Dd), so it is not independent evidence; the level-deviation result is
also fragile to FE (year FE vs quarter FE). The current baseline uses row-level
Du, Dd, Du-Dd and does not report A-T.

The scripts retain project-root-relative paths; running them from this location
requires adjusting ROOT or restoring the original locations.
