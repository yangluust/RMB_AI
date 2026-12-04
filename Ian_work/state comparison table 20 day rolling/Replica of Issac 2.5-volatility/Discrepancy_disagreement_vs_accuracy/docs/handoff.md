# Presentation handoff

Completed numerical build for disagreement_accuracy_english_presentation.

The user requested exactly two English figures in this folder: one quarterly comparison and one horizontally arranged three-target case figure with a vertical USD/CNY axis. The selected cases all use observation date 2017-06-20.

The main results were read rather than re-estimated. Case plotting values and raw accounting components were reconstructed from the protected institution observations and compared with the saved diagnostic cells.

Authority: output/results.json and the three plotting tables. README.md and this handoff are generated; do not hand-edit reported numbers. Parameter choices are in config/presentation.json; definitions and selection limits are in docs/specification.md.

Actual input/code/config/environment identities are in output/run_metadata.json. Numerical checks are in output/validation.json; independent saved-output checks are in output/independent_validation.json after running the verifier. Visual review is recorded separately and is reset by a rebuild. SOURCE_MANIFEST.csv is the current module inventory.

Existing project context is preserved in output/audit/context_snapshots/. The immutable protection baseline is output/audit/protection_before.json. These export views do not change any existing model specification or source data.
