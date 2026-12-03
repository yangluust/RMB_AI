# M3: daily Z + Lbin dummies

Base sample with Lbin and daily Z (232,165 rows, 1,214 dates), controls, FE and inference: see ../REGRESSION_SPECIFICATION.md.

\[
Y=\alpha+\beta_+Z^{daily+}_{t-1}+\beta_-Z^{daily-}_{t-1}
+\sum_{b\neq\text{1-10}}\delta_b\mathbf{1}\{L\in b\}
+\gamma'X+\mu_i+\lambda_{q(t)}+\eta_h+\varepsilon.
\]

- Daily FD at t-1, split after sign; common across rows on day t.
- Does recent flow matter once spell age is controlled?
