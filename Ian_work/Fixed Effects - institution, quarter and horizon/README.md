# Fixed Effects: institution, quarter and horizon

This folder contains the downstream construction for the forecast-behavior
fixed effects.

- `decision_quarter` is built from the current observation date `date`.
- `company` is the institution fixed-effect field.
- `horizon_month_21d` is the main horizon field, using 21 fixing days per bin.
- `horizon_week_5d` is the robustness horizon field, using 5 fixing days per
  bin while keeping the time FE at the calendar quarter.
- `target_id` is retained as source data but no target fixed-effect identifier
  is constructed in this specification.

The source event panel remains in
`../(preset)Cumulative Fixing Deviation between two adjustments/input/`.
Run the builder from this folder with:

```bash
python3 code/build_behavior_fe_panel.py
```

The `code/`, `config/`, `docs/`, and `output/` subfolders contain the
implementation, saved choices, specification, and generated analysis view.
