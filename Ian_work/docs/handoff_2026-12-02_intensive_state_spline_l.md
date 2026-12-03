# Handoff: intensive-state ladder switches duration from Lbin to the L spline

Date: 2026-12-02.

Status (2026-12-03): the coefficients below are the spline ladder while early-quarter days were still filled from the previous quarter. Signed I1 is −18.81 (t −1.19), insignificant. The Lbin coefficient on that same filled sample is −18.75 (t −1.20), in `output/lbin_ladder_archive/`. The later ladder, which leaves those days missing, is −43.61 (t −2.52) and is recorded in `handoff_2026-12-02_intensive_state_min_qtd.md`. The five-measurement file was not re-estimated after that change.

## What changed

Inside `Baseline Regression M2 intensive state` only.

- `I0_intensive_m2` is unchanged: Lbin dummies, replication controls including `vol_z`. It still matches Signed Revision `main` at max|diff| = 0 across 18 terms (n = 4,398) and is written before the ladder. It is the replication check, not the comparison baseline.
- The state ladder now uses the five natural-cubic columns `L_spline_1`…`L_spline_5` and still excludes `vol_z`. The ladder is `I0_state_baseline`, I1, I2, I3, the Du/Dd split, and the five state measurements in `code/run_state_robustness.py`.
- Knots stay 10, 30, 70, 150. The columns are merged from `Baseline Regression M2 L-spline C-kink (Extensive)/output/regressors/parent_with_regressors.csv.gz` on `date × company × target_id`. All 4,398 intensive rows match. The basis is not refit on the intensive sample. The five coefficients are controls, not a duration result.

## What did not change

Extensive M1–M4, the C-kink estimation, Signed Revision, Absolute Revision Size, cleaned M2, and the 21-day module. No new extensive entry point. Spline knots were not retuned. Gelbach stays retired. The sample file was not rebuilt; `vol_z` remains a column and is omitted from the ladder.

## Where the numbers live

- Current replication: `output/results/replication_lbin/`
- Current ladder: `output/results/spline/`
- Run record, including the spline-source hash: `output/results/run_record.json`
- Archived Lbin ladder without `vol_z`: `output/lbin_ladder_archive/`
- Archived Lbin ladder with `vol_z`: `output/with_vol_z_archive/`

## Reading, from the saved spline output

I1 signed `state_high` is −18.81 (se 15.81, t −1.19, p 0.235). Absolute `state_high` is +30.63 (se 13.34, t 2.30, p 0.022). I2 signed slope interactions are 34.56 (t 0.63) and 7.28 (t 0.46). Relative to the archived Lbin ladder, the I1 coefficients moved by less than 1 bp. The pre-specified slope test still does not leave zero. I3 remains an extension.

The note `intensive_state_logic_flow.md` in the legacy folder now writes the ladder equations with \(f(L)\) and keeps Lbin on I0 only.

## Rebuild

```bash
cd "Baseline Regression M2 intensive state"
/usr/local/bin/python3.13 code/run_models.py
/usr/local/bin/python3.13 code/run_state_robustness.py
```

`run_models.py` aborts before writing the ladder if the I0 gate fails. Do not call patsy on the intensive `L` range.
