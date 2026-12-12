# Handoff: I3 removed from the intensive-state module

Date: 2026-12-02.

The L-band kink is still an early design, so it is no longer estimated in `Baseline Regression M2 intensive state`. The active ladder is I0–I2. `config/specs.json` has no kink model and no knot block. `code/build_state_sample.py` no longer builds `W`, `X`, or the band interactions. `code/run_models.py` no longer estimates `I3_kink_extension`.

The current sample and `output/results/` were rebuilt after the removal. Signed I0 still matches Signed Revision `main` before the ladder is written.

`output/with_vol_z_archive/` and `output/lbin_ladder_archive/` still contain the kink results from those earlier runs. They are unchanged historical copies. The extensive C-kink module is unchanged; the intensive spline columns are still merged from its regressor file.

The note `intensive_state_logic_flow.md` no longer has an I3 equation.
