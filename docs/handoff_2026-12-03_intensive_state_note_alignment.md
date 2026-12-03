# Handoff: intensive-state notes aligned to the saved coefficients

Date: 2026-12-03.

The Chinese note `intensive_state_logic_flow.md` lives in the legacy folder. Its English companion is `Baseline Regression M2 intensive state/intensive_state_logic_flow_EN.md`. Both now follow the saved files. Where a draft and a coefficient file disagreed, the coefficient file was kept.

## Signed state coefficient, four saved estimates

| Specification | Sample | I1 on signed Y | File |
|---|---:|---|---|
| `vol_z` kept, Lbin, early quarter filled | 4,398 | −39.33 (t −2.26) | `output/with_vol_z_archive/` |
| no `vol_z`, Lbin, early quarter filled | 4,398 | −18.75 (t −1.20, p 0.230) | `output/lbin_ladder_archive/` |
| no `vol_z`, spline, early quarter filled | 4,398 | −18.81 (t −1.19, p 0.235) | `output/results/spline/state_robustness.csv` |
| no `vol_z`, spline, missing early quarter left missing | 3,630 | −43.61 (t −2.52, p 0.012) | `output/results/spline/I1_state_main/results.json` |

−18.81 and −18.75 are different estimates. The first is the spline row in the filled-sample measurement file. The second is the Lbin archive. Both are insignificant. The move from insignificant to significant is the sample rule that stops filling the first days of the quarter. Replacing Lbin with the spline, on the filled sample, does not by itself make the coefficient significant. No Lbin estimate was saved on the 3,630-row sample.

`state_robustness.csv` has 28 rows. Three have p < 0.05: main I1 on absolute size (p 0.022), expanding I1 on absolute size (p 0.020), and lag-20 absolute state × Z+ (−102.59, t −2.26, p 0.024). Signed slope interactions stay with zero in all five measurements. The file was not re-estimated after the fill was stopped. `code/run_state_robustness.py` would overwrite it if run on the current sample.

The state label is quarter-to-date volatility through the previous day, and only after 10 prior returns in the quarter. `state comparison table quaterly volatility/code/build_qvol_comparison.py` builds `qtd_vol_bp` from returns through t−1.

## Drafts

`DEPRECATED_intensive_state_logic_flow_prev.md` and `DEPRECATED_intensive_state_logic_flow_deepseek.md` in the legacy folder are marked 已废弃. The deepseek PDF was renamed `DEPRECATED_intensive_state_logic_flow_deepseek.pdf` and given a cover page that says so. The current note is `intensive_state_logic_flow.md` and the PDF next to it. The same PDF is copied into `Baseline Regression M2 intensive state/`. Stale build files `body.html` and `doc.html` under `.pdf_build/intensive_state/` were removed. `gelbach/gelbach_contributions_doc.png`, regenerated for the deepseek draft, was removed. The 2026-11-28 Gelbach archive figure remains.

The current note's appendix lists five open items. The first is the sample split: `state_robustness.csv` is still the filled 4,398, and Section 6 is the unfilled 3,630. The other four are unchanged: no two-way clustering, no winsorized regression, no `verify_models.py`, and no `kink_tests.csv`. Section 9 states that the downward and upward state coefficients were estimated separately and that no equality test was run. The deepseek PDF body after the cover stays the frozen 2026-12-02 render. Its markdown says not to rebuild those eight pages.
