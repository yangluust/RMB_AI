# Full-information equilibrium

Computes the equilibrium in `docs/full-information-equilibrium-computation.md`, Algorithms 1 to 5, its steady state, Algorithm 6, and the responses to shocks from that steady state, Algorithms 7 to 9. The configured values are in `config/` and are listed in Section 6 of that memo.

From this directory:

```powershell
uv sync
uv run python scripts/pipeline/run_equilibrium.py
uv run python scripts/pipeline/run_steady_state.py
uv run python scripts/pipeline/run_shock_responses.py
uv run python scripts/pipeline/run_second_best.py
uv run python scripts/report/plot_comparative_statics.py
uv run python scripts/report/plot_shock_responses.py
uv run python scripts/report/plot_second_best_impulses.py
uv run python -m unittest discover -s test
```

A run of the equilibrium overwrites `output/equilibrium/paths.csv` and `output/equilibrium/run_record.json`. A run of the steady state overwrites `output/steady_state/steady_state.csv` and `output/steady_state/run_record.json`. A run of the shock responses overwrites `output/shock_responses/responses.csv` and `output/shock_responses/run_record.json`. Each row of `responses.csv` is one shock, one persistence, and one date, and each variable is its difference from the steady state.

A run of `run_second_best.py` computes the second-best (`SB-0`), commitment (`SB-C`), and Markov-perfect (`MPE`) policies in `docs/intervention-incomplete-information-second-best.md` from `config/second-best.yaml`, and overwrites `output/second_best/losses.csv`, `impulses.csv`, `first_date_rules.csv`, `sign_scan.csv`, and `run_record.json`.

`plot_comparative_statics.py` overwrites the three figures of memo Section 6.1 in `output/steady_state/figures/`. `plot_shock_responses.py` reads the saved shock responses, so it runs after `run_shock_responses.py`, and overwrites the three figures of memo Section 6.2 in `output/shock_responses/figures/`. `plot_second_best_impulses.py` reads `output/second_best/impulses.csv`, so it runs after `run_second_best.py`, and overwrites the six shock-response figures of `docs/intervention-incomplete-information-second-best.md` Section 7 in `output/second_best/figures/`.

A failed check raises `CheckFailed`, names the check and its date where it has one, and does not write the files of that run.
