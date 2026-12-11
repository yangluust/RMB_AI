# Full-information equilibrium

Computes the equilibrium in `docs/full-information-equilibrium-computation.md`, Algorithms 1 to 5, and its steady state, Algorithm 6. The configured values are in `config/` and are listed in Section 6 of that memo.

From this directory:

```powershell
uv sync
uv run python scripts/pipeline/run_equilibrium.py
uv run python scripts/pipeline/run_steady_state.py
uv run python scripts/report/plot_comparative_statics.py
uv run python -m unittest discover -s test
```

A run of the equilibrium overwrites `output/equilibrium/paths.csv` and `output/equilibrium/run_record.json`. A run of the steady state overwrites `output/steady_state/steady_state.csv` and `output/steady_state/run_record.json`. The plot script overwrites the three figures of memo Section 6.1 in `output/steady_state/figures/`. A failed check raises `CheckFailed`, names the check and its date where it has one, and does not write those files.
