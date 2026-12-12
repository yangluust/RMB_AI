# M1: cumulative Z, no L

Base sample (232,178 rows, 1,216 dates), controls, FE and inference: see ../REGRESSION_SPECIFICATION.md.

\[
Y=\alpha+\beta_+Z^{cum+}+\beta_-Z^{cum-}+\gamma'X+\mu_i+\lambda_{q(t)}+\eta_h+\varepsilon.
\]

- Outcomes: Du, Dd, Du-Dd (direct and derived); D descriptive.
- No Lbin dummies.
- This is the old-baseline object on the common sample; it should reproduce a
  positive cumulative association if the old result is sample-robust.
- Output: `output/results.json`, `output/coefficients.csv`.
