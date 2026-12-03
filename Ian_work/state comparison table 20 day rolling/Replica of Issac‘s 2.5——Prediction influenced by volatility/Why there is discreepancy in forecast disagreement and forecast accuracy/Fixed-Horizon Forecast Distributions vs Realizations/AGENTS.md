# Fixed-horizon plotting module

- Read docs/specification.md, config/figure.json and docs/handoff.md (after the initial build). This child module owns fixed-horizon plots; the parent same-observation-day three-case rule applies only to its original figure.
- Follow the active root and parent instructions, econ-research-workflow and immutable input boundaries. Do not execute upstream estimators or overwrite parent figures/results.
- Run `/usr/local/bin/python3.13 -B code/build_figure.py --config config/figure.json`, then `/usr/local/bin/python3.13 -B code/verify_figure.py` from this module. Paths resolve from script location. Only outputs owned by this module may be regenerated.
- Read current source forecasts at exact horizon_fixing_days, use source target_fixing_date for realizations, and retain all usable targets/institutions/outliers. The blue center is a median; the red segment is an actual fixing. Preserve every raw forecast; derived statistics belong in output/.
- Code and settings live in code/ and config/. Specifications/status live in docs/. Data tables, codebook and runtime/validation records live in output/. The main PNG is at module root, vector PDF in output/pdf/. Never hand-edit plotted numbers, README.md or generated docs/handoff.md.
- Rebuilds reset output/visual_review.json to pending. After fresh PNG/PDF review, use `code/verify_figure.py --visual-review-notes "<actual observations>"` to record inspection with current output hashes. Independent verification alone does not imply visual review.
- Preserve output/audit/protection_before.json. Original parent documents, source code, figures and outputs covered by this record must remain byte-identical. Parent/root instruction maintenance and the parent support-status handoff are outside that scientific-asset baseline.
- The runtime is observed, not locked; the root is not a Git repository. Do not claim upstream reconstruction or full environment locking. No randomness is used.
