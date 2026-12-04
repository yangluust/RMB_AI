# M1–M4 controls trace (2026-11-20)

Question: did the earliest M1–M4 versions have controls and FE, and is any
baseline regression missing controls or FE?

Short answer:

- **FE: yes** in all four M1–M4 models, in both the design and the code.
- **Controls: yes in the design/spec; the pre-fix code omitted them.** The
  pre-fix `run_model.py` passed only `Z + Lbin` to `fit()`; `CONTROLS` was
  declared but never appended.
- This is a **spec–code mismatch that predates the 2026-11-20 move**. The
  `run_model.py` mtime is 2026-11-17 23:33:34; the copy into
  `Baseline Regression extensive margin/` was hash-verified and the fit code
  was not edited.
- No baseline regression is missing **both** controls and FE. M1–M4 is the
  only baseline family whose **code** has zero controls; every audited
  baseline module retains FE.

**Update (2026-11-20): fixed and rerun.** `run_model.py` now appends `CONTROLS`
to every M1–M4 fit and asserts they are present. The pre-fix no-controls
outputs are archived at `output/no_controls_archive/`; current results use
controls. See §5.

## 1. Timeline

| Time | Event |
|---|---|
| 2026-11-17 23:33:34 | `code/run_model.py` last modified |
| 2026-11-17 23:33:06 | `config/diagnostics.json` last modified |
| 2026-11-17 23:34:35 | `M1/M2 .../REGRESSION_SPECIFICATION.md` last modified |
| 2026-11-20 03:04 | module copied to `Baseline Regression extensive margin/`; source/destination hashes matched |
| 2026-11-20 03:05–03:06 | parent and M1–M4 outputs rerun after move; old result backups matched no-controls fits exactly |
| 2026-11-20 03:05 | `build_panel.py` edited only to make gzip deterministic (`mtime=0`) |
| 2026-11-20 03:04–03:06 | `run_model.py` not edited; mtime remains 2026-11-17 |

The move did not rewrite `fit()`. The no-controls behaviour is in the file
that existed before the move.

## 2. Spec vs code

`REGRESSION_SPECIFICATION.md` says:

- controls: \(G^+,G^-,P,R^+,R^-,B^+,B^-,V\);
- FE: institution, observation quarter, horizon;
- "All use the same base standard, controls and FE."

`AGENTS.md` repeats the controls list and the FE list.

`code/run_model.py`:

```python
CONTROLS = ["Gplus", "Gminus", "prior_log", "Rplus", "Rminus",
            "Bplus", "Bminus", "vol_z"]
MODELS = {"M1": {"terms": ["Zcumplus", "Zcumminus"]},
          "M2": {"terms": ["Zcumplus", "Zcumminus"] + LBD},
          "M3": {"terms": ["Zdailyplus", "Zdailyminus"] + LBD},
          "M4": {"terms": LBD}}
...
terms = MODELS[model]["terms"]
results = {k: fit(df, k, terms) for k in ["Du", "Dd", "Dminus"]}
```

`CONTROLS` never enters `terms`; `fit()` receives only \(Z\) and Lbin. The
parent's `base_sample` still requires controls to be non-missing, so the
regression is "controls-available sample, controls omitted from RHS."

FE are implemented: `FE = ["company", "decision_quarter", "horizon_bin"]`,
and `absorb(..., FE)` / `ols_cluster(..., FE, ...)` are used.

## 3. Numeric proof

Pre-fix stored M2 (no controls; now archived at
`output/no_controls_archive/M2_results.json`):

| Outcome | Term | Stored coefficient | Stored t |
|---|---|---:|---:|
| Du | Zcumminus | 0.00231718 | 3.73648 |
| Du | Zcumplus | −0.00336994 | −1.68125 |
| Dd | Zcumplus | 0.00582651 | 1.88336 |
| Dd | Zcumminus | −0.00089267 | −1.76115 |

Replication on the same parent:

| Specification | Du Z− | t | Dd Z+ | t |
|---|---:|---:|---:|---:|
| no controls (stored-spec) | 0.00231718 | 3.73648 | 0.00582651 | 1.88336 |
| controls included | 0.00153717 | 2.61417 | 0.00391020 | 1.25768 |

The pre-fix numbers match the no-controls fit to numerical precision and do
not match the controls-included fit. This establishes that the pre-fix M1–M4
outputs were generated without controls, despite the spec.

Post-fix current M2 (`M2 Cumulative Z plus L/output/results.json`):

| Outcome | Term | Current coefficient | Current t |
|---|---|---:|---:|
| Du | Zcumminus | 0.00153717 | 2.61417 |
| Du | Zcumplus | −0.00017348 | −0.08939 |
| Dd | Zcumplus | 0.00391020 | 1.25768 |
| Dd | Zcumminus | 0.00004204 | 0.08158 |

These match the controls-included fit and the cleaned M2 raw benchmark. The
existing `output/r2_comparison.csv` also matches the post-fix controls-included
R² values exactly, which indicates that the R² file had already been generated
from a controls-included run; only the per-model `results.json` files were
stale/no-controls.

## 4. Baseline audit: controls and FE

| Module | Controls in code? | FE in code? | Note |
|---|---|---|---|
| New M1–M4 (`Baseline Regression extensive margin/`) | **No pre-fix; fixed 2026-11-20** | **Yes** (company, quarter, horizon) | spec says controls; code omitted them pre-fix |
| `Baseline Regression 21d rolling/` | Yes (G±, P, R±, B±, V) | Yes | full M2-style set |
| `Baseline Regression M2 intensive margin/` | Yes (G±, P, R±, B±, V) | Yes | size models |
| `Baseline Regression cleaned M2 (pooled c)/` | Yes (G±, P, R±, B±, V) | Yes | cleaned models |
| Legacy `Baseline Regression/` main | Yes, but narrower: V, R, X×V | Yes (company, quarter, horizon) | earlier baseline; no G/prior/basket |
| Legacy `Baseline Regression 20261015ver net Z/` | Yes (Z±, V, interactions, market, basket, prior) | Yes | sole-primary net baseline |
| Legacy `Baseline Regression normalized absolute Z/` | Yes (X, V, X×V, \|R\|, \|B\|, P) | Yes | normalized absolute-Z baseline |
| Legacy `Baseline Regression previous-day (non-cunulative)/` | Yes (Z±, V, interactions, market, basket, prior) | Yes | previous-day version |
| Legacy `01/02/03 ... by Horizon/` | Yes | Yes (institution + quarter; horizon FE dropped by design) | not zero FE |
| Legacy `After Baseline Regression-- Interaction/` | Yes | Yes | interaction/marginal-effect analyses |
| `A-T replication/` | Yes (lags, market, basket) | Year FE | separate advisor check, not baseline |

Conclusion:

- **No baseline regression has zero FE.** The horizon modules intentionally
  drop the horizon FE but retain institution and quarter FE; they are not
  "no FE."
- **M1–M4 is the only baseline family whose code has zero controls.** Every
  other baseline module has at least some controls, though the legacy main
  baseline has a narrower set (V and R) than the new M2-style controls.
- The mismatch is therefore localized to `run_model.py`, not spread across
  the baseline project.

## 5. Fix applied (2026-11-20)

1. `run_model.py` now appends `CONTROLS` to every model:
   `terms = MODELS[model]["terms"] + CONTROLS`.
2. It asserts that every fitted term set contains all `CONTROLS`.
3. The pre-fix no-controls `results.json`/`coefficients.csv` and the
   `r2_comparison.csv` snapshot are archived at
   `output/no_controls_archive/` with a manifest.
4. M1–M4 were rerun. M2 Du \(Z^-\) is now 0.001537 (t 2.614), not 0.002317
   (t 3.736). The other three models changed as well.
5. The cleaned M2 module already uses the controls-included spec; its raw
   benchmark now matches the fixed M2 exactly.

Do not overwrite the archived no-controls outputs; they are useful as a
provenance record of the implementation error.
