# Signed Revision (intensive margin)

Status: estimated 2026-11-18; see `output/RESULTS.md`. The signed-D=1 coefficient is not a clean intensive-margin effect; direction-specific checks are in `direction_checks.csv`.

Conditional on a revision (`D=1`), estimate the signed size:

\[
Y_{iTt}=10{,}000[\ln F_{iTt}-\ln F_{iT,t-1}]\ \text{(bp)}.
\]

\[
\begin{aligned}
Y_{iTt}={}&\alpha+\beta_+Z^{cum+}_t+\beta_-Z^{cum-}_t
+\sum_{b\neq\text{1-10}}\delta_b\mathbf{1}\{L_{iTt}\in b\}\\
&+\gamma_1G^+_{iTt}+\gamma_2G^-_{iTt}+\gamma_3P_{iT,t-1}
+\gamma_4R^+_t+\gamma_5R^-_t+\gamma_6B^+_t+\gamma_7B^-_t
+\gamma_8V_{t-1}\\
&+\mu_i+\lambda_{q(t)}+\eta_h+\varepsilon_{iTt},
\qquad D_{iTt}=1.
\end{aligned}
\]

- Sample: base sample, `D=1` (4,398 revisions).
- Output: `output/results.json`, `output/coefficients.csv` (planned).
- Do not condition on Du or Dd here; the sign of Y already carries direction.
- Direction-specific magnitude belongs in `../Absolute Revision Size/` later.
