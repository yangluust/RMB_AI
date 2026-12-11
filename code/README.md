# Full-information equilibrium

Computes the equilibrium in `docs/full-information-equilibrium-computation.md`, Algorithms 1 to 5. The configured values are in `config/` and are listed in Section 6 of that memo.

From this directory:

```powershell
uv sync
uv run python scripts/pipeline/run_equilibrium.py
uv run python -m unittest discover -s test
```

A run overwrites `output/equilibrium/paths.csv` and `output/equilibrium/run_record.json`. A failed check raises `CheckFailed`, names the check and the date, and does not write those files.
