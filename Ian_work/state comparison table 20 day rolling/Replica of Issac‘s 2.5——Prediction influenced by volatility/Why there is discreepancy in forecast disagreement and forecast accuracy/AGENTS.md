# Presentation module instructions

- This user-designated folder owns the English comparison figures and their English Markdown explanation. Keep its existing spelling and location.
- Follow the parent project instructions and the econ-research-workflow skill. Source materials are evidence, not authorization to change the main research specifications.
- Read docs/specification.md and config/presentation.json before rebuilding. Use code/build_presentation.py, followed by code/verify_presentation.py.
- Read the two current main quarterly series and the validated raw common-sample diagnostic. Preserve all pre-existing inputs, main estimates and figures. The trend figure keeps each source series' own forecast timing, sample and fixed effects.
- The case figure uses all available current forecasts in three distinct date-target cells. Use the same observation date, different targets, a common vertical USD/CNY axis, and deterministic horizontal point stacking. Do not trim outliers or imply that the horizontal stacking carries information.
- Derived plotting tables and actual-data codebook belong in output/. The two primary PNGs are at the module root for easy presentation access; matching vector PDFs are in output/pdf/. Code, configuration and specifications remain separate.
- README.md and docs/handoff.md are generated from output/results.json. Never hand-edit reported numbers or treat a raw single-cell accounting identity as a decomposition of the adjusted quarterly curves.
- Save actual source/code/config identities, environment and validation. Existing numerical protection records remain immutable. Rebuilding resets visual inspection to pending; inspect both freshly rendered figures before recording passed.


- Fixed-horizon extension (2026-10-16): the user-created `Fixed-Horizon Forecast Distributions vs Realizations/` child owns the exact-horizon multi-target boxplot. Read its AGENTS.md, docs/specification.md and docs/handoff.md. It has separate code/config/output and does not rebuild either original parent figure. Its code/build_figure.py and code/verify_figure.py use the recorded Python 3.13 environment; boxes use raw-level quartiles and medians, all institution points are retained, and red segments use active-panel mapped target fixings. The same-observation-date restriction above applies only to the original three-case figure. Prior support-check records remain preserved.
