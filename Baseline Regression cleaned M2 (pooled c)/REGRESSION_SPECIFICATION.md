# Cleaned M2 (pooled c): specification

Status: cleaned parent and M2 extensive/intensive models estimated, 2026-11-20.
\(c=0.4221\), fixed. This module is additive to the raw M2 results.

## 1. Cleaning

For each report state \(r\), with raw report level \(f_r\) and prior
same-target consensus \(F_r\),

\[
b_r=\frac{f_r-cF_r}{1-c},\qquad c=0.4221.
\]

The held cleaned level is carried forward on non-report days. The cleaned
prior control is

\[
P^{clean}_{it}=\log b_{i,t-1},
\]

where \(b_{i,t-1}\) is the held cleaned level on the previous fixing day.
The cleaned revision is

\[
Y^{clean}_{it}=10000\left(\log b_{it}-\log b_{i,t-1}\right).
\]

Cleaned directions:

\[
D^{clean}_{it}=\mathbf 1\{Y^{clean}_{it}\ne0\},\quad
D^{u,clean}_{it}=\mathbf 1\{Y^{clean}_{it}>0\},\quad
D^{d,clean}_{it}=\mathbf 1\{Y^{clean}_{it}<0\}.
\]

A cleaned exactly-zero revision stays \(D=1\) in the overall/signed/absolute
models and is excluded from the cleaned directional groups. There are zero
such revisions in this sample.

## 2. Sample and coverage

- M2 base sample: 2017-01-04 to 2021-12-31, \(h\le252\), valid prior,
  cumulative Z, controls; **232,178 rows / 1,216 dates**.
- D=1 revisions: **4,398**.
- Base rows with cleaned prior: **231,446**; missing **732**.
- D=1 with cleaned revision: **4,386**; missing **12**.
- D=0 artificial cleaned revisions: **0**.
- Cleaned zeros at D=1: **0**.
- Direction changes at D=1: **260** (95 raw up \(\to\) cleaned down;
  165 raw down \(\to\) cleaned up).
- Raw up/down: **1,676 / 2,710**; cleaned up/down: **1,746 / 2,640**.
- Raw revision reconciliation: max absolute difference
  \(2.3\times10^{-13}\) bp over 4,387 matched revisions.

## 3. Extensive margin

Outcome \(D^u_{it}\) or \(D^d_{it}\), LPM. The exposure block is the M2
cumulative-Z + Lbin block:

\[
D_{it}=\alpha+\beta_+ Z^{cum+}_{it}+\beta_- Z^{cum-}_{it}
+\sum_b \gamma_b Lbin_{b,it}+X_{it}'\delta+FE_i+FE_q+FE_h+\varepsilon_{it}.
\]

All models include controls \(G^+,G^-,P,R^+,R^-,B^+,B^-,V\);
\(P\) is `prior_log` in raw models and `cleaned_prior_log` in cleaned
models.

Cleaned extensive comparisons:

- same rows, raw outcomes, raw prior (`E_raw_same_*`);
- same rows, raw outcomes, cleaned prior (`E_clean_prior_*`);
- same rows, cleaned-direction outcomes, cleaned prior (`E_clean_dir_*`).

Total \(D\) is reported for completeness; the M2 extensive outcomes of
interest are \(D^u,D^d\).

## 4. Intensive margin

Conditional on \(D=1\). Signed size:

\[
Y_{it}=\alpha+\beta_+ Z^{cum+}_{it}+\beta_- Z^{cum-}_{it}
+\sum_b \gamma_b Lbin_{b,it}+X_{it}'\delta+FE+\varepsilon_{it}.
\]

Absolute size uses \(|Y_{it}|\), and analogously for cleaned
\(|Y^{clean}_{it}|\). The cleaned directional models use the cleaned sign:

\[
|Y^{clean}_{it}|\quad\text{on}\quad D^{u,clean}_{it}=1
\quad\text{or}\quad D^{d,clean}_{it}=1.
\]

Reported decompositions:

| Model | Outcome | Direction group | Prior |
|---|---|---|---|
| `I_raw_full_*` | raw \(Y\)/\(|Y|\) | raw \(D,D^u,D^d\) | raw |
| `I_raw_same_*` | raw \(Y\)/\(|Y|\) | raw, cleaned sample | raw |
| `I_clean_signed_all` / `I_clean_abs_all` | cleaned | raw \(D=1\) | cleaned |
| `I_clean_abs_clean_up/down` | cleaned | **cleaned** | cleaned |
| `I_raw_abs_clean_up/down` | raw | **cleaned** | raw |
| `I_clean_abs_raw_up/down` | cleaned | raw | cleaned |

The user-requested main intensive result is
`I_clean_abs_clean_up/down`: cleaned outcome, cleaned sign reclassification.

## 5. Inference and fixed c

- FE: institution, observation quarter, horizon bin.
- Cluster: fixing date; CR1 with \(t(G-1)\).
- \(c\) is fixed at 0.4221. Standard errors do not include first-stage
  estimation uncertainty in c.
- Cleaning mechanically scales the outcome by \(1/(1-c)=1.73\). Report
  rescaled cleaned coefficients \((1-c)\hat\beta_{clean}\) or standardized
  effects when comparing to raw coefficients.

## 6. What this module does not establish

- It does not resolve the same-day report-timing problem in the c sample.
- It does not establish a structural private-belief parameter.
- It does not make the cleaned coefficient causal.
- It does not modify the raw M2 modules.
