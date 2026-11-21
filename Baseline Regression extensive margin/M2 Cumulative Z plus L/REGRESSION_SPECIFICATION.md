# M2: cumulative Z + Lbin dummies

Base sample with Lbin (232,178 rows, 1,216 dates), controls, FE and inference: see ../REGRESSION_SPECIFICATION.md.

\[
Y=\alpha+\beta_+Z^{cum+}+\beta_-Z^{cum-}
+\sum_{b\neq\text{1-10}}\delta_b\mathbf{1}\{L\in b\}
+\gamma'X+\mu_i+\lambda_{q(t)}+\eta_h+\varepsilon.
\]

- Lbin dummies, reference 1-10; edges in the module specification.
- Does the cumulative association survive within-Lbin variation?
- Report Z coefficients, Lbin coefficients, N and dates.
