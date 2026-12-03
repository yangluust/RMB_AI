# M4: Lbin only

Base sample with Lbin (232,178 rows, 1,216 dates), controls, FE and inference: see ../REGRESSION_SPECIFICATION.md.

\[
Y=\alpha+\sum_{b\neq\text{1-10}}\delta_b\mathbf{1}\{L\in b\}
+\gamma'X+\mu_i+\lambda_{q(t)}+\eta_h+\varepsilon.
\]

- No Z. Lbin dummies show the hazard shape relative to 1-10.
- If M2 kills Z and M4 shows a strong L pattern, the duration interpretation is
  consistent; it is not a proof.
