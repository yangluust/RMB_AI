---
geometry:
  - margin=0.8in
header-includes:
  - \usepackage{algorithm}
  - \usepackage{algpseudocode}
  - \usepackage{longtable}
  - \usepackage{array}
  - \usepackage{booktabs}
  - \usepackage{microtype}
  - \usepackage{xcolor}
  - \definecolor{sigred}{HTML}{C62828}
  - \AtBeginEnvironment{longtable}{\footnotesize}
  - \setlength{\tabcolsep}{4pt}
---

# Effect of the Offshore–Onshore CNY–CNH Spread on the PBOC Central Parity Rate and Fixing-Defense Plateaus (2022–2026)

## Key Findings

**Bloomberg consensus surprise mirrors mechanical fixing intervention.** Rather than capturing an independent source of market information, the Bloomberg consensus fixing surprise closely tracks how far the PBOC's daily Central Parity Rate departs from its mechanical two-pillar pricing rule. Whenever the central bank actively leans against market forces, Bloomberg forecasts behave like the fixed mechanical benchmark, making the consensus surprise a direct empirical mirror of the PBOC's discretionary intervention wedge (Section 7.3, Table 2).

**Offshore pressure triggers a one-sided fixing defense.** The offshore–onshore exchange-rate spread predicts PBOC fixing intervention asymmetrically. Only when offshore markets are pushing the yuan weaker than onshore spot does the central bank systematically lean against the wind with a stronger-than-formula fixing; when offshore markets trade stronger than onshore spot, the spread carries essentially no predictive power for the fixing wedge (Section 7.4, Table 3).

**The response is episode-level rather than day-to-day.** The PBOC's reaction to offshore depreciation pressure works primarily through sustained, regime-level shifts in its fixing stance—shifts that show up as period-specific intercepts in static within-subperiod regressions. Once those subperiod intercepts strip out the persistent policy bias from the static residual, day-to-day movements in the offshore–onshore spread have essentially no remaining effect on the fixing error (Section 7.5, Table 4).

---

This memo documents the econometric specification, algorithmic pseudocode, and reproducible empirical results for the effect of the day-$t$ offshore–onshore exchange-rate spread $\ell_t = \ln(S_t^{\mathrm{CNH}} / S_t^{\mathrm{CNY}})$ on the PBOC Central Parity Rate (CPR) $S_{t+1}^{CP}$. Using an asymmetric piecewise-linear specification ($\ell_t^+ = \max(\ell_t, 0)$, $\ell_t^- = \min(\ell_t, 0)$), it tests whether $\ell_t$ improves static CPR formula fit, evaluates how $\ell_t$ predicts three measures of the PBOC's fixing wedge—within-subperiod static OLS residuals ($e_{t+1}^{\mathrm{stat}}$), mechanical `regime_2` ($c = 0$) counterfactual residuals ($e_{t+1}^{\mathrm{mech}}$), and Bloomberg consensus surprise ($s_{t+1}$)—and documents the near-constant CPR fixing-defense plateaus from Segment 8 (`2022-09-01`) through `2026-12-23`.

All numerical outputs are generated programmatically in `spread_results.json` and `run_record.json` under `code/output/cnh_cny_cpr_spread/`.

---

## 1. Econometric Specification

### 1.1 Baseline CPR Fixing Regression

Following `docs/cpr-deviation-replication.md`, let $n = 0, \dots, N-1$ index Chinese fixing dates $d_0 < \dots < d_{N-1}$ in `cleaned_data/pillar_construction/new_pillar1724.xlsx`. The dependent variable on predictor date $d_n$ is the one-step-ahead log fixing change:

$$
y_n = \ln\!\left(\frac{S_{n+1}^{CP}}{S_n^{CP}}\right). \tag{E-1}
$$

The baseline regressor vector $x_n^{(r)}$ uses the 16:30 Beijing / 17:30 Tokyo onshore spot close $S_n^{CL} = S_n^{\mathrm{CNY}}$ and CFETS basket pillars:

- **`regime_2` (2-pillar):** $x_n^{(2)} = \big(\ln(S_n^{CL}/S_n^{CP}),\; \ln(S_{n+1}^{NT}/S_n^{CP})\big)^\top$.
- **`regime_3` (3-pillar):** $x_n^{(3)} = \big(\ln(S_n^{CL}/S_n^{CP}),\; \ln(S_{n+1}^{NT}/S_n^{CP}),\; \ln(S_n^{DT}/S_n^{CP})\big)^\top$.

### 1.2 Asymmetric Offshore–Onshore Spread Specification

From the aligned Tokyo 17:30 / Beijing 16:30 panel (`cleaned_data/bloomberg_t173_alignment/cny_cnh_tokyo1730_aligned.csv`), define the day-$t$ offshore–onshore log spread:

$$
\ell_t = \ln\!\left(\frac{S_t^{\mathrm{CNH}}}{S_t^{\mathrm{CNY}}}\right). \tag{E-2}
$$

Under USD/CNY quotation, $\ell_t > 0$ means offshore CNH trades **weaker** than onshore CNY (offshore depreciation pressure), while $\ell_t < 0$ means CNH trades **stronger** than CNY (offshore appreciation pressure). Because $\ln(S_t^{\mathrm{CNY}}/S_t^{CP})$ is already in the baseline equation, augmenting the model with $\ell_t$ directly tests whether offshore $S_t^{\mathrm{CNH}}$ at $t$ has incremental explanatory power for $S_{t+1}^{CP}$ beyond onshore $S_t^{\mathrm{CNY}}$.

Decomposing $\ell_t = \ell_t^+ + \ell_t^-$ into its positive and negative parts $\ell_t^+ = \max(\ell_t, 0)$ and $\ell_t^- = \min(\ell_t, 0)$, the asymmetric spread specification (`asym_l`, estimated with an intercept matching `include_intercept: true`) is:

$$
y_t = c + \gamma^\top x_t^{(r)} + \beta_+\,\ell_t^+ + \beta_-\,\ell_t^- + \varepsilon_t. \tag{E-3}
$$

Equation (E-3) nests the symmetric linear spread ($\beta_+ = \beta_-$). Using the strictly within-segment Newey–West HAC covariance matrix $\widehat{\Sigma}$, we test slope symmetry ($H_0\!: \beta_+ = \beta_-$) via the two-sided Wald $z$-statistic and joint relevance ($H_0\!: \beta_+ = \beta_- = 0$) via the 2-df $\chi^2$ Wald statistic:

$$
z_{\mathrm{eq}} = \frac{\hat{\beta}_+ - \hat{\beta}_-}{\sqrt{\widehat{\Sigma}_{++} + \widehat{\Sigma}_{--} - 2\widehat{\Sigma}_{+-}}}, \qquad
W_{\mathrm{joint}} = \begin{pmatrix}\hat{\beta}_+ \\ \hat{\beta}_-\end{pmatrix}^\top \widehat{\Sigma}_{\pm}^{-1} \begin{pmatrix}\hat{\beta}_+ \\ \hat{\beta}_-\end{pmatrix}, \qquad
p_{\mathrm{joint}} = \exp\!\left(-\tfrac{1}{2}W_{\mathrm{joint}}\right). \tag{E-4}
$$

### 1.3 Static CPR Residuals and Direct Fixing-Wedge Regressions

To evaluate how day-$t$ offshore–onshore pressure $(\ell_t^+, \ell_t^-)$ predicts the PBOC's realized day-$(t+1)$ fixing wedge, we estimate:

$$
w_{t+1} = c_w + \beta_+\,\ell_t^+ + \beta_-\,\ell_t^- + u_{t+1} \tag{E-5}
$$

for three complementary wedge measures $w_{t+1}$:

1. **Within-subperiod baseline static OLS residual ($e_{t+1}^{\mathrm{stat}}$):** For each configured subperiod $s \in \{1, \dots, 9\}$, estimate baseline static OLS (with intercept $\hat{c}_s$) under regime $r_s$ and form:

$$
e_{t+1}^{\mathrm{stat}} = y_t - \hat{c}_s - \hat{\gamma}_s^\top x_t^{(r_s)}, \qquad t \in R_s. \tag{E-6}
$$

Because $\hat{c}_s$ forces zero mean residual within every subperiod and unconstrained `regime_3` estimation absorbs part of the Counter-Cyclical Factor (CCF) into $\hat{\gamma}_s$, $e_{t+1}^{\mathrm{stat}}$ isolates *within-segment day-to-day surprises* around that segment's fitted rule.

2. **Mechanical `regime_2` ($c = 0$) counterfactual residual ($e_{t+1}^{\mathrm{mech}}$):** Estimate pooled `regime_2` baseline OLS **without an intercept** ($c = 0$) across Segments 1, 3, 5, 7, and 9 ($N = 733$) to obtain fixed mechanical 2-pillar weights $\hat{\gamma}_{\mathrm{reg2}}$, and evaluate the total discretionary deviation on all 9 subperiods ($N = 1{,}532$) and the post-`2023-06-28` pillar sample ($N = 275$):

$$
\hat{\gamma}_{\mathrm{reg2}} = \arg\min_{\gamma \in \mathbb{R}^2} \sum_{t \in \mathrm{reg2}} \big(y_t - \gamma^\top x_t^{(2)}\big)^2, \qquad
e_{t+1}^{\mathrm{mech}} = y_t - \hat{\gamma}_{\mathrm{reg2}}^\top x_t^{(2)}. \tag{E-7}
$$

3. **Bloomberg (BBG) consensus surprise ($s_{t+1}$):** $s_{t+1} = \ln(\mathrm{CNYMUSD}_{t+1}) - \ln(\mathrm{FCCNYFIX}_{t+1})$ from `rawdata/FCCNYFIX-CNYMUSD.xlsx`, evaluated on the full 2018–2023 9-segment overlap ($N = 1{,}221$, with and without Segment 8) and on the post-`2023-06-28` sample (`2023-06-29`–`2026-12-23`, $N = 848$).

### 1.4 Near-Constant CPR Plateau Detection

To identify episodes in which the PBOC effectively pins $S_t^{CP}$ (causing unconstrained OLS slope $\hat{\beta}_{\mathrm{CL}}$ to collapse toward zero), we apply a deterministic rolling-range detector to `CNYMUSD` from `2022-09-01` (start of Segment 8) through `2026-12-23`. For each fixing index $i \in \{0, \dots, N_{\mathrm{pl}}-1\}$ with centered slice $[\max(0, i - \lfloor W_{\mathrm{pl}}/2 \rfloor),\; \min(N_{\mathrm{pl}}, i + \lfloor W_{\mathrm{pl}}/2 \rfloor + 1)]$ of length at least $\min(10, W_{\mathrm{pl}})$, date $i$ is marked flat iff:

$$
\max_{u \in \text{slice}(i)} S_u^{CP} - \min_{u \in \text{slice}(i)} S_u^{CP} \le r_{\max}. \tag{E-8}
$$

Contiguous flat runs separated by gaps of at most $g_{\max}$ fixing days are merged, and merged spells of length at least $D_{\min}$ fixing days are retained as detected plateaus.

---

## 2. Inputs, Configuration, and Admissible Ranges

All runtime parameters and project-relative paths are stored in `code/config/cnh-cny-cpr-spread.yaml` (resolved relative to `code/`):

- **Paths (`paths`):** non-empty strings pointing to existing files:
  - `pillar_workbook`: `../cleaned_data/pillar_construction/new_pillar1724.xlsx` (must contain all 10 required pillar columns with unique strictly increasing `Date` and strictly positive non-missing values in `{S_CP, close, StDT, St+1NT, Sbart+1}`).
  - `aligned_cny_cnh_csv`: `../cleaned_data/bloomberg_t173_alignment/cny_cnh_tokyo1730_aligned.csv` (must contain `Date`, `usdcnh_t173`, `usdcny_t173`, `log_cnh_over_cny` with unique strictly increasing dates and strictly positive non-missing quotes).
  - `bloomberg_workbook`: `../rawdata/FCCNYFIX-CNYMUSD.xlsx`, `bloomberg_sheet_name`: `"bloomberg consensus"` (validated via `load_bloomberg_consensus_workbook`, skipping row-2 `#NAME?` BDH anchors and requiring strictly positive unique increasing dates with `FCCNYFIX` dates covered by `CNYMUSD`).
  - `output_directory`: `output/cnh_cny_cpr_spread`.
- **Estimation parameters (`estimation`):**
  - `include_intercept`: boolean (`true`).
  - `close_identity_tolerance` $\tau_{\mathrm{cl}} > 0$ (`1.0e-12`): maximum allowed $|\mathrm{close}_n - S_n^{\mathrm{CNY}}|$ across all non-missing pillar close dates.
  - `sensitivity_exclude_segment` $s_{\mathrm{ex}}$: integer in $\{1, \dots, K\}$ (`8`).
  - `max_predictor_gap_days` $G_{\max}$: integer $\ge 1$ (`14`), bounding the calendar-day gap between each post-sample Bloomberg realization date and its preceding aligned T173 predictor date.
- **Regimes & subperiods (`regimes`, `subperiods`):** exact mapping `{"regime_2", "regime_3"}` to unique `(name, source_column)` pairs, and $K = 9$ strictly non-overlapping chronological segments $(a_s, b_s, r_s)$ from `2017-02-20` to `2023-06-28` matching `code/config/cpr-deviation.yaml`. Let $p_{\max} = \max_r (|\mathcal{X}_r| + 2 + \mathbb{I}[\text{include\_intercept}])$.
- **Plateau detection (`plateau_detection`):** ISO `start_date` (`2022-09-01`), integers `window_days` $W_{\mathrm{pl}} \ge 2$ (`20`), `min_run_days` $D_{\min} \ge 2$ (`20`), `merge_gap_days` $g_{\max} \ge 0$ (`5`), and real `max_range_rmb` $r_{\max} > 0$ (`0.030`), plus `highlight_segments` (`Seg. 8` and `Seg. 9`).
- **Plot & output settings (`plot`, `output`):** figure dimensions (`12.5 x 6.8`, `160` dpi), `show_grid: false`, palette colors, axis bounds, `filename: "cpr_2022_2026_plateaus.png"`, `results_filename: "spread_results.json"`, and `run_record_filename: "run_record.json"`.

---

## 3. Complete Tasks

The pipeline executes five complete tasks in order via `RunCnhCnySpreadAnalysis`.

### Task 1: Validate Configuration and Load Aligned Data (`ValidateSpreadConfigAndData`)

Load `code/config/cnh-cny-cpr-spread.yaml` and verify every admissibility rule in Section 2 via `StopUnless`. Compute SHA-256 digests $H_{\mathrm{in}}$ of the pillar workbook, aligned CNY–CNH CSV, and Bloomberg consensus workbook. Read all three sources, verifying $|R_{\mathrm{raw}}| \ge p_{\max} + 2$ and that every non-missing pillar `close` exists in the aligned CSV with $|\mathrm{close}_n - S_n^{\mathrm{CNY}}| \le \tau_{\mathrm{cl}}$. Construct predictor-date log variables $y_n$ via (E-1), baseline log ratios $\ln(v_{n,\mathrm{col}}/S_n^{CP})$, $\ell_n$ via (E-2), $\ell_n^+ = \max(\ell_n, 0)$, and $\ell_n^- = \min(\ell_n, 0)$. Filter to complete rows $R_{\mathrm{comp}}$ having no missing values across all required raw and constructed columns, verify $|R_{\mathrm{comp}}| > p_{\max}$, and compile spread distribution audit statistics $A_{\mathrm{data}}$. Return $(\mathcal{C}, R_{\mathrm{comp}}, A_{\mathrm{al}}, B_{\mathrm{bbg}}, H_{\mathrm{in}}, A_{\mathrm{data}})$.

### Task 2: Estimate Static Spread OLS and Counterfactual Residuals (`EstimateStaticSpreadOls`)

Partition $R_{\mathrm{comp}}$ into the $K$ configured subperiods $R_s$ (verifying $|R_s| > 0$ via `StopUnless`) and post-sample rows $R_{\mathrm{post}} = \{r \in R_{\mathrm{comp}} \mid r.\mathrm{Date} > b_K\}$. Record offshore–onshore spread summary statistics ($\bar{\ell}$, SD, min/max, sign counts, and share of $\ell_t > 0$ days) for each regime, each subperiod, and the post-sample extension.

1. **Pooled by regime:** For each $r \in \{\texttt{regime\_2}, \texttt{regime\_3}\}$ and each $m \in (\texttt{base}, \texttt{asym\_l})$, stack all rows belonging to segments with regime $r$, call `OlsWithinSegmentHac` with segment IDs so Newey–West cross-products never cross segment boundaries, and compute Wald statistics (E-4) for `asym_l`.
2. **Per subperiod & within-subperiod static residuals:** For each segment $s = 1, \dots, K$ and each $m \in (\texttt{base}, \texttt{asym\_l})$, fit `OlsWithinSegmentHac` on $R_s$ under regime $r_s$. For $m = \texttt{base}$, verify full rank via `StopUnless` and store the within-subperiod static OLS residuals $e_{t+1}^{\mathrm{stat}}$ via (E-6) in $U_{\mathrm{stat}}$.
3. **Mechanical `regime_2` ($c = 0$) formula & counterfactual residuals:** Fit `OlsWithinSegmentHac` without an intercept on the stacked `regime_2` rows (verifying sufficient rows and full rank via `StopUnless`) to obtain $\hat{\gamma}_{\mathrm{reg2}}$, and evaluate $e_{t+1}^{\mathrm{mech}}$ via (E-7) on all 9-segment rows ($U_{\mathrm{mech}}$) and post-sample rows ($U_{\mathrm{mech,post}}$).
4. **Post-sample extension:** If $|R_{\mathrm{post}}| > 0$, fit `OlsWithinSegmentHac` on $R_{\mathrm{post}}$ under both `regime_2` and `regime_3` baseline regressors across $m \in (\texttt{base}, \texttt{asym\_l})$.

Return $(E_{\mathrm{stat}}, \mathcal{U})$, where $\mathcal{U} = (U_{\mathrm{stat}}, U_{\mathrm{mech}}, U_{\mathrm{mech,post}})$.

### Task 3: Estimate Direct Fixing-Wedge Regressions (`EstimateDirectWedgeRegressions`)

Attach realized next-fixing Bloomberg consensus surprise $s_{t+1}$ (when present in $B_{\mathrm{bbg}}$) to every row in $\mathcal{U}$.

1. **Residual diagnostics:** For $e_{t+1}^{\mathrm{stat}}$ (`all_segments`, `regime_2`, `regime_3`) and $e_{t+1}^{\mathrm{mech}}$ (`all_segments`, `regime_2`, `regime_3`, `post_sample`), compute mean, SD, RMSE, MAE, within-segment $\hat{\rho}(1)$ via `WithinSegmentLag1Autocorr`, and Pearson correlation with $s_{t+1}$ (all overlapping dates and excluding segment $s_{\mathrm{ex}}$).
2. **Direct asymmetric spread regressions (E-5):** Fit `OlsWithinSegmentHac` (with intercept) on $(\ell_t^+, \ell_t^-)$ and compute Wald equality and joint tests (E-4) for:
   - Within-subperiod static OLS residual $e_{t+1}^{\mathrm{stat}}$ (`all_segments`, `regime_2`, `regime_3`; within-segment HAC).
   - Mechanical `regime_2` ($c = 0$) residual $e_{t+1}^{\mathrm{mech}}$ (`all_segments`, `regime_2`, `regime_3`, and `post_sample` `2023-06-29`–`2024-08-14`).
   - Bloomberg surprise $s_{t+1}$ across the full 2018–2023 9-segment overlap, overlap excluding segment $s_{\mathrm{ex}}$, and post-sample realization dates $d_{\mathrm{real}} > b_K$ (locating via binary search the latest aligned T173 date $d_{\mathrm{pred}} < d_{\mathrm{real}}$ with non-missing $\ell_{d_{\mathrm{pred}}}$ and verifying $d_{\mathrm{pred}}$ exists and $d_{\mathrm{real}} - d_{\mathrm{pred}} \le G_{\max}$ via `StopUnless`).

Return $E_{\mathrm{wedge}}$.

### Task 4: Detect Near-Constant CPR Plateaus (`DetectCprPlateaus`)

Filter `CNYMUSD` dates in $B_{\mathrm{bbg}}$ to $d \ge d_{\mathrm{pl}}$ (`2022-09-01`), verifying $|D_{\mathrm{pl}}| \ge W_{\mathrm{pl}}$ via `StopUnless`. Flag flat dates via (E-8), extract contiguous runs, merge runs separated by gaps $\le g_{\max}$, and retain spells of length $\ge D_{\min}$. For each retained plateau, compute start/end dates, fixing-day count, min/max $S_t^{CP}$, full-spell range in pips, SD of $\Delta S_t^{CP}$ in pips, and mean level Bloomberg wedge $(S_t^{CP} - \mathrm{FCCNYFIX}_t)\times 10^4$. Also compute overall and inside-vs.-outside mean $|\Delta S_t^{CP}|$ in pips. Return $E_{\mathrm{pl}}$.

### Task 5: Save Analysis Artifacts (`SaveSpreadArtifacts`)

Create $\mathcal{C}.\text{output\_directory}$ if missing, write `spread_results.json` containing $(A_{\mathrm{data}}, E_{\mathrm{stat}}, E_{\mathrm{wedge}}, E_{\mathrm{pl}})$, and write `run_record.json` containing UTC timestamp, loaded configuration $\mathcal{C}$, input SHA-256 hashes $H_{\mathrm{in}}$, artifact paths, and summary counts. Return the saved payload and record.

### Programmatic Figure Generation (`code/scripts/report/plot_cpr_2022_2026_plateaus.py`)

A separate report script reads `code/output/cnh_cny_cpr_spread/run_record.json`, `spread_results.json`, `rawdata/FCCNYFIX-CNYMUSD.xlsx`, and `cleaned_data/bloomberg_t173_alignment/cny_cnh_tokyo1730_aligned.csv`, and renders `code/output/cnh_cny_cpr_spread/figures/cpr_2022_2026_plateaus.png` (minimal styling, `show_grid: false`, LaTeX math symbols). The top panel plots $S_t^{CP}$, onshore spot $S_t^{\mathrm{CNY}}$, and the $+2\%$ upper band $1.02\,S_t^{CP}$ with dashed Segment 8–9 boundaries and shaded plateaus `P1`–`P8`; the bottom panel plots the level fixing wedge $S_t^{CP} - \mathrm{FCCNYFIX}_t$ (in pips) with identical shading.

---

## 4. Algorithmic Pseudocode

```{=latex}
\begin{algorithm}[H]
\caption{CNY--CNH spread effect on CPR: orchestration and validation}
\begin{algorithmic}[1]
\Require path \texttt{config\_path} to \texttt{cnh-cny-cpr-spread.yaml}
\Ensure \texttt{spread\_results.json} and \texttt{run\_record.json} in $\mathcal{C}.\text{output\_directory}$
\Function{RunCnhCnySpreadAnalysis}{\texttt{config\_path}}
  \State $\mathcal{C}, R_{\mathrm{comp}}, A_{\mathrm{al}}, B_{\mathrm{bbg}}, H_{\mathrm{in}}, A_{\mathrm{data}} \gets$ \Call{ValidateSpreadConfigAndData}{\texttt{config\_path}}
  \State $E_{\mathrm{stat}}, \mathcal{U} \gets$ \Call{EstimateStaticSpreadOls}{$R_{\mathrm{comp}}, \mathcal{C}.\mathcal{R}, \mathcal{C}.\mathcal{S}, \mathcal{C}.\text{include\_intercept}$}
  \State $E_{\mathrm{wedge}} \gets$ \Call{EstimateDirectWedgeRegressions}{$\mathcal{U}, A_{\mathrm{al}}, B_{\mathrm{bbg}}, \mathcal{C}.b_K, \mathcal{C}.s_{\mathrm{ex}}, \mathcal{C}.G_{\max}$}
  \State $E_{\mathrm{pl}} \gets$ \Call{DetectCprPlateaus}{$B_{\mathrm{bbg}}, \mathcal{C}.\text{plateau\_detection}$}
  \State \Return \Call{SaveSpreadArtifacts}{$\mathcal{C}, H_{\mathrm{in}}, A_{\mathrm{data}}, E_{\mathrm{stat}}, E_{\mathrm{wedge}}, E_{\mathrm{pl}}$}
\EndFunction
\Function{ValidateSpreadConfigAndData}{\texttt{config\_path}}
  \State load YAML configuration $\mathcal{C}$ from \texttt{config\_path}
  \State \Call{StopUnless}{all sections, input paths, scalar bounds, regimes $\mathcal{R}$, non-overlapping subperiods $\mathcal{S}$, and plateau bounds are valid, ``invalid config''}
  \State compute SHA-256 digests $H_{\mathrm{in}}$ of pillar workbook, aligned CSV, and Bloomberg workbook
  \State read pillar rows $R_{\mathrm{raw}}$, aligned map $A_{\mathrm{al}}$, and Bloomberg consensus $B_{\mathrm{bbg}}$
  \State \Call{StopUnless}{$|R_{\mathrm{raw}}| \ge p_{\max}+2$, pillar dates are unique/increasing, and non-missing rates are $>0$, ``invalid pillar data''}
  \For{$n \gets 0$ \textbf{to} $|R_{\mathrm{raw}}| - 1$}
    \State $d_n \gets R_{\mathrm{raw}}[n].\mathrm{Date}$
    \If{$R_{\mathrm{raw}}[n].\mathrm{close} \ne \texttt{None}$}
      \State \Call{StopUnless}{$d_n \in A_{\mathrm{al}}$ \textbf{and} $|R_{\mathrm{raw}}[n].\mathrm{close} - A_{\mathrm{al}}[d_n].S^{\mathrm{CNY}}| \le \mathcal{C}.\tau_{\mathrm{cl}}$, ``close alignment mismatch''}
    \EndIf
    \State compute $y_n$ via (E-1), baseline log ratios $\ln(v_{n,\mathrm{col}}/S_n^{CP})$, $\ell_n$ via (E-2), $\ell_n^+ = \max(\ell_n,0)$, $\ell_n^- = \min(\ell_n,0)$
  \EndFor
  \State retain complete rows $R_{\mathrm{comp}}$ with no missing required fields; compute spread audit $A_{\mathrm{data}}$
  \State \Call{StopUnless}{$|R_{\mathrm{comp}}| > p_{\max}$, ``insufficient complete rows''}
  \State \Return $\mathcal{C}, R_{\mathrm{comp}}, A_{\mathrm{al}}, B_{\mathrm{bbg}}, H_{\mathrm{in}}, A_{\mathrm{data}}$
\EndFunction
\end{algorithmic}
\end{algorithm}
```

```{=latex}
\begin{algorithm}[H]
\caption{CNY--CNH spread effect on CPR: static estimation, wedge regressions, and plateaus}
\begin{algorithmic}[1]
\Function{EstimateStaticSpreadOls}{$R_{\mathrm{comp}}, \mathcal{R}, \mathcal{S}, \text{include\_intercept}$}
  \For{each segment $s \in \mathcal{S}$}
    \State $R_s \gets [r \in R_{\mathrm{comp}} \mid a_s \le r.\mathrm{Date} \le b_s]$; \Call{StopUnless}{$|R_s| > 0$, ``empty subperiod''}
  \EndFor
  \State $R_{\mathrm{post}} \gets [r \in R_{\mathrm{comp}} \mid r.\mathrm{Date} > b_K]$; record spread summaries ($\bar{\ell}$, SD, sign counts, share $\ell_t > 0$) by regime, subperiod, and post-sample
  \For{each $r \in (\texttt{regime\_2}, \texttt{regime\_3})$ and each $m \in (\texttt{base}, \texttt{asym\_l})$}
    \State stack segments of regime $r$ and call \Call{OlsWithinSegmentHac}{$y, X, \text{seg\_ids}$} (plus Wald (E-4) for \texttt{asym\_l})
  \EndFor
  \For{each segment $s \in \mathcal{S}$ and each $m \in (\texttt{base}, \texttt{asym\_l})$}
    \State call \Call{OlsWithinSegmentHac}{$y_s, X_s, \texttt{None}$} on $R_s$ under regime $r_s$
    \If{$m = \texttt{base}$}
      \State \Call{StopUnless}{not rank-deficient, ``rank-deficient baseline static OLS''}; append $e_{t+1}^{\mathrm{stat}}$ via (E-6) to $U_{\mathrm{stat}}$
    \EndIf
  \EndFor
  \State stack \texttt{regime\_2} rows (\Call{StopUnless}{$|R_{\mathrm{reg2}}| > |\mathcal{R}[\texttt{regime\_2}]|$, ``insufficient regime\_2 rows''}); fit no-intercept \Call{OlsWithinSegmentHac}{$y, X^{(2)}, \text{seg\_ids}$} (\Call{StopUnless}{not rank-deficient, ``rank-deficient mechanical OLS''}) to obtain $\hat{\gamma}_{\mathrm{reg2}}$
  \State evaluate $e_{t+1}^{\mathrm{mech}}$ via (E-7) on all 9-segment rows ($U_{\mathrm{mech}}$) and $R_{\mathrm{post}}$ ($U_{\mathrm{mech,post}}$)
  \If{$|R_{\mathrm{post}}| > 0$}
    \State fit \Call{OlsWithinSegmentHac}{$y_{\mathrm{post}}, X_{\mathrm{post}}, \texttt{None}$} on $R_{\mathrm{post}}$ under \texttt{regime\_2} and \texttt{regime\_3} across $m \in (\texttt{base}, \texttt{asym\_l})$
  \EndIf
  \State \Return $E_{\mathrm{stat}}, \mathcal{U} = (U_{\mathrm{stat}}, U_{\mathrm{mech}}, U_{\mathrm{mech,post}})$
\EndFunction
\Function{EstimateDirectWedgeRegressions}{$\mathcal{U}, A_{\mathrm{al}}, B_{\mathrm{bbg}}, b_K, s_{\mathrm{ex}}, G_{\max}$}
  \State attach realized $s_{t+1}$ from $B_{\mathrm{bbg}}$ to each row of $U_{\mathrm{stat}}$, $U_{\mathrm{mech}}$, and $U_{\mathrm{mech,post}}$
  \State compute residual diagnostics (mean, SD, RMSE, MAE, \Call{WithinSegmentLag1Autocorr}{$\cdot$}, and Pearson $r$ with $s_{t+1}$ with/without $s_{\mathrm{ex}}$) for $e^{\mathrm{stat}}$ and $e^{\mathrm{mech}}$
  \State fit \texttt{asym\_l} via (E-5) and \Call{OlsWithinSegmentHac}{$\cdot$} (plus Wald (E-4)) for $e^{\mathrm{stat}}$ (all, \texttt{regime\_2}, \texttt{regime\_3}), $e^{\mathrm{mech}}$ (all, \texttt{regime\_2}, \texttt{regime\_3}, post), and $s_{t+1}$ (full 9-segment overlap and overlap excl. $s_{\mathrm{ex}}$)
  \For{each post-sample Bloomberg date $d_{\mathrm{real}} > b_K$}
    \State locate latest aligned date $d_{\mathrm{pred}} < d_{\mathrm{real}}$ with non-missing $\ell_{d_{\mathrm{pred}}}$ via binary search
    \State \Call{StopUnless}{$d_{\mathrm{pred}}$ exists \textbf{and} $d_{\mathrm{real}} - d_{\mathrm{pred}} \le G_{\max}$, ``missing or stale post-sample predictor''}
    \State append $(s_{d_{\mathrm{real}}}, \ell_{d_{\mathrm{pred}}}^+, \ell_{d_{\mathrm{pred}}}^-)$ to $P_{\mathrm{post}}$
  \EndFor
  \State fit \texttt{asym\_l} via \Call{OlsWithinSegmentHac}{$\cdot$} on $P_{\mathrm{post}}$
  \State \Return $E_{\mathrm{wedge}}$
\EndFunction
\Function{DetectCprPlateaus}{$B_{\mathrm{bbg}}, \mathcal{P}$}
  \State $D_{\mathrm{pl}} \gets \text{sorted}(\{d \in B_{\mathrm{bbg}}.\text{cpr} \mid d \ge \mathcal{P}.d_{\mathrm{pl}}\})$; \Call{StopUnless}{$|D_{\mathrm{pl}}| \ge \mathcal{P}.W_{\mathrm{pl}}$, ``insufficient plateau dates''}
  \For{$i \gets 0$ \textbf{to} $|D_{\mathrm{pl}}| - 1$}
    \State mark $\text{flat}[i]$ via centered rolling range check (E-8) using $\mathcal{P}.W_{\mathrm{pl}}$ and $\mathcal{P}.r_{\max}$
  \EndFor
  \State extract contiguous flat runs, merge gaps $\le \mathcal{P}.g_{\max}$, retain runs of length $\ge \mathcal{P}.D_{\min}$, and summarize each plateau plus inside/outside $|\Delta S^{CP}|$
  \State \Return $E_{\mathrm{pl}}$
\EndFunction
\end{algorithmic}
\end{algorithm}
```

```{=latex}
\begin{algorithm}[H]
\caption{CNY--CNH spread effect on CPR: artifact saving and shared helpers}
\begin{algorithmic}[1]
\Function{SaveSpreadArtifacts}{$\mathcal{C}, H_{\mathrm{in}}, A_{\mathrm{data}}, E_{\mathrm{stat}}, E_{\mathrm{wedge}}, E_{\mathrm{pl}}$}
  \State write \texttt{spread\_results.json} and \texttt{run\_record.json} to $\mathcal{C}.\text{output\_directory}$
  \State \Return saved payload and run record
\EndFunction
\Function{OlsWithinSegmentHac}{$y, X, \text{seg\_ids}$}
  \State $(n, p) \gets \text{shape}(X)$; \Call{StopUnless}{$n > p$, ``insufficient OLS observations''}
  \If{$\mathrm{rank}(X) < p$}
    \State \Return $\{\texttt{rank\_deficient}: \text{true}, n, p, \mathrm{rank}(X)\}$
  \EndIf
  \State $\hat{\beta} \gets \arg\min_\beta \|y - X\beta\|_2^2$; $e \gets y - X\hat{\beta}$; compute $R^2$, $\bar{R}^2$, residual SD
  \State $L_{\mathrm{NW}} \gets \max(1, \lfloor 4(n/100)^{2/9} \rfloor)$; set $\text{seg\_ids} \gets \mathbf{0}_n$ if \texttt{None}
  \State $U \gets X \odot e$; $S \gets U^\top U$
  \For{$\ell \gets 1$ \textbf{to} $L_{\mathrm{NW}}$}
    \State $w_\ell \gets 1 - \ell / (L_{\mathrm{NW}} + 1)$; $\Gamma_\ell \gets \mathbf{0}_{p \times p}$
    \For{each unique segment $s$ in $\text{seg\_ids}$}
      \State $U_s \gets U[\text{seg\_ids} = s]$
      \If{$|U_s| > \ell$}
        \State $\Gamma_\ell \gets \Gamma_\ell + U_s[\ell:]^\top U_s[:-\ell]$
      \EndIf
    \EndFor
    \State $S \gets S + w_\ell (\Gamma_\ell + \Gamma_\ell^\top)$
  \EndFor
  \State $\widehat{\Sigma} \gets \frac{n}{n-p}(X^\top X)^{-1} S (X^\top X)^{-1}$; compute $\mathrm{SE}$, $t$, two-sided normal $p$-values, and \Call{WithinSegmentLag1Autocorr}{$e, \text{seg\_ids}$}
  \State \Return estimation dictionary
\EndFunction
\Function{WithinSegmentLag1Autocorr}{$v, \text{seg\_ids}$}
  \State collect all consecutive non-missing within-segment pairs $(v_{k-1}, v_k)$ across unique segments in $\text{seg\_ids}$
  \If{pair count $M_1 < 3$ \textbf{or} zero variance}
    \State \Return $\{\rho_1: \texttt{None}, M_1\}$
  \EndIf
  \State \Return $\{\rho_1: \text{Pearson}(v_{\text{lag}}, v_{\text{cur}}), M_1\}$
\EndFunction
\Function{StopUnless}{\texttt{check}, \texttt{message}}
  \If{\textbf{not} \texttt{check}}
    \State raise \texttt{CheckFailed}(\texttt{message}) and abort without writing outputs
  \EndIf
\EndFunction
\end{algorithmic}
\end{algorithm}
```

---

## 5. Function Mapping Table

| Narrative location | Layer | Pseudocode name | Python implementation (`code/src/cnh_cny_cpr_spread/pipeline.py`) |
|---|---|---|---|
| Section 3 (entry) | Orchestration | `RunCnhCnySpreadAnalysis` | `run_cnh_cny_spread_analysis` |
| Section 3, Task 1 | Wrapper | `ValidateSpreadConfigAndData` | `validate_spread_config_and_data` |
| Section 3, Task 2 | Wrapper | `EstimateStaticSpreadOls` | `estimate_static_spread_ols` |
| Section 3, Task 3 | Wrapper | `EstimateDirectWedgeRegressions` | `estimate_direct_wedge_regressions` |
| Section 3, Task 4 | Wrapper | `DetectCprPlateaus` | `detect_cpr_plateaus` |
| Section 3, Task 5 | Wrapper | `SaveSpreadArtifacts` | `save_spread_artifacts` |
| Section 3, Tasks 2–3 | Helper | `OlsWithinSegmentHac` | `ols_within_segment_hac` |
| Section 3, Task 3 & Helper 1 | Helper | `WithinSegmentLag1Autocorr` | `within_segment_lag1_autocorr` |
| Section 3, Tasks 1–4 & Helper 1 | Helper | `StopUnless` | `stop_unless` |

---

## 6. Narrative–Pseudocode Consistency Self-Check and Audit

### 6.1 Eight-Criterion Self-Check

1. **Mapping:** Pass — all 9 functions (1 orchestration, 5 wrappers, 3 helpers) are mapped in Section 5 with narrative location, layer, pseudocode name, and Python symbol.
2. **Notation:** Pass — every symbol in Sections 1–3 ($\mathcal{C}, R_{\mathrm{comp}}, A_{\mathrm{al}}, B_{\mathrm{bbg}}, H_{\mathrm{in}}, A_{\mathrm{data}}$; $y_n, \ell_t, \ell_t^+, \ell_t^-, e_{t+1}^{\mathrm{stat}}, e_{t+1}^{\mathrm{mech}}, \hat{\gamma}_{\mathrm{reg2}}, \mathcal{U}$; $\tau_{\mathrm{cl}}, s_{\mathrm{ex}}, G_{\max}, \widehat{\Sigma}, z_{\mathrm{eq}}, W_{\mathrm{joint}}$; and $W_{\mathrm{pl}}, r_{\max}, g_{\max}, D_{\min}$) matches the pseudocode one-to-one.
3. **Steps:** Pass — every narrative step appears once in order across wrappers and helpers; repeated operations (`OlsWithinSegmentHac`, `WithinSegmentLag1Autocorr`, `StopUnless`) live solely in shared helpers; `RunCnhCnySpreadAnalysis` adds no computation.
4. **Inputs and outputs:** Pass — `Require`, `Ensure`, and `Return` match Sections 2–3.
5. **Mathematics:** Pass — equations (E-1)–(E-8) match signs, indices, and operators across narrative, pseudocode, and Python code.
6. **Subroutines:** Pass — every `\Call{...}{...}` matches the exact function name in Section 5.
7. **Terminology:** Pass — terms (`base`, `asym_l`, `within_subperiod_static_residual`, `mechanical_regime2_residual`, `spread_results.json`, `run_record.json`) are used verbatim.
8. **Edge cases:** Pass — missing close/spread dates, rank-deficient static or mechanical design matrices, empty post-sample sets, missing post-sample predictors or stale predictor gaps $> G_{\max}$, zero-variance autocorrelation/correlation, and short plateau slices are handled explicitly without fallback masking.

### 6.2 Audit Summary

- **Trace:** Pass — every symbol is initialized before read and either consumed downstream or returned; every argument is read.
- **Finite rules:** Pass — every loop and binary search has explicit finite bounds.
- **Checks:** Pass — every `StopUnless` names its condition, pass rule, and abort action (`CheckFailed`); close identity checks independent Bloomberg `usdcny_t173` against pillar `close`.
- **Constants:** Pass — configuration parameters are validated once in `ValidateSpreadConfigAndData` and never mutated.
- **Terms & Inputs:** Pass — all terms resolve to Sections 1–3 and every input has an explicit admissible range in Section 2.
- **Unresolved gaps:** None.

---

## 7. Empirical Results

All figures and tables below are generated programmatically from `code/output/cnh_cny_cpr_spread/spread_results.json`.

### 7.1 Data Alignment and Spread Distribution

- **Exact onshore close alignment:** Across all $1{,}839$ raw pillar rows (`2017-01-03`–`2024-08-15`), `close` matches aligned `usdcny_t173` with `max_abs_diff = 0.0` and zero missing dates. Retaining complete rows yields $1{,}836$ rows (dropping only `2023-02-07`, `2023-02-08`, and `2024-08-15`, identical to `code/src/cpr_deviation/pipeline.py`).
- **9-segment sample ($N = 1{,}532$, `2017-02-20`–`2023-06-28`):** $\ell_t$ averages $+4.62$ bps (SD $13.11$ bps, min $-66.3$ bps, max $+70.8$ bps), with $\ell_t > 0$ on $999$ days ($65.2\%$), $\ell_t < 0$ on $523$ days ($34.1\%$), and $\ell_t = 0$ on $10$ days.
- **Post-`2023-06-28` pillar extension ($N = 275$, `2023-06-29`–`2024-08-14`):** $\ell_t$ averages $+14.98$ bps (SD $10.89$ bps) and is strictly positive on $269/275$ days ($97.8\%$).

### 7.2 Static OLS Fit: Baseline vs. Asymmetric Spread Specification

#### Table 1. Static OLS Pooled by Regime and Post-Sample Extension (Within-Segment Newey–West HAC SEs)

| Sample & Regime | Model | $N$ | $R^2$ | $\bar{R}^2$ | SD (bps) | $\hat{\rho}(1)$ | Parameter Estimates (HAC $t$, $p$) |
|---------------|------------|----:|------:|------:|------:|------:|--------------------------------------------------|
| **`regime_2`** (Segs 1, 3, 5, 7, 9) | Baseline | 733 | 0.96035 | 0.96024 | 5.535 | +0.459 | $\hat{\beta}_{\mathrm{CL}}=0.907$, $\hat{\beta}_{\mathrm{NT}}=0.726$ |
| | $+\,\ell_t^+,\ell_t^-$ | 733 | 0.96035 | 0.96013 | 5.535 | +0.460 | $\hat{\beta}_+=-0.0047$ ($p=0.886$), $\hat{\beta}_-=+0.0008$ ($p=0.985$); eq. $p=0.914$, joint $p=0.989$ |
| **`regime_3`** (Segs 2, 4, 6, 8) | Baseline | 799 | 0.69273 | 0.69157 | 12.524 | +0.385 | $\hat{\beta}_{\mathrm{CL}}=0.328$, $\hat{\beta}_{\mathrm{NT}}=0.608$, $\hat{\beta}_{\mathrm{DT}}=0.362$ |
| | $+\,\ell_t^+,\ell_t^-$ | 799 | 0.69551 | 0.69359 | 12.467 | +0.375 | $\hat{\beta}_+=+0.0182$ ($p=0.822$), \textcolor{sigred}{\textbf{$\boldsymbol{\hat{\beta}_-=+0.2227}$ ($\boldsymbol{t=+2.25,\; p=0.025}$)}}; eq. $p=0.172$, \textcolor{sigred}{\textbf{joint $\boldsymbol{p=0.041}$}} |
| **Post (`regime_2`)** (`2023-06-29`–`2024-08-14`) | Baseline | 275 | 0.23603 | 0.23041 | 6.765 | +0.209 | $\hat{\beta}_{\mathrm{CL}}=0.032$, $\hat{\beta}_{\mathrm{NT}}=0.170$ |
| | $+\,\ell_t^+,\ell_t^-$ | 275 | 0.23872 | 0.22745 | 6.778 | +0.205 | $\hat{\beta}_+=+0.0220$ ($p=0.644$), $\hat{\beta}_-=-0.5527$ ($p=0.123$); eq. $p=0.111$, joint $p=0.288$ |
| **Post (`regime_3`)** (`2023-06-29`–`2024-08-14`) | Baseline | 275 | 0.31084 | 0.30321 | 6.449 | +0.186 | $\hat{\beta}_{\mathrm{CL}}=0.029$, $\hat{\beta}_{\mathrm{NT}}=0.174$, $\hat{\beta}_{\mathrm{DT}}=0.170$ |
| | $+\,\ell_t^+,\ell_t^-$ | 275 | 0.31515 | 0.30242 | 6.429 | +0.176 | $\hat{\beta}_+=-0.0121$ ($p=0.816$), \textcolor{sigred}{\textbf{$\boldsymbol{\hat{\beta}_-=-0.7240}$ ($\boldsymbol{p=0.006}$; 5 neg. days)}}; \textcolor{sigred}{\textbf{eq. $\boldsymbol{p=0.009}$}}, \textcolor{sigred}{\textbf{joint $\boldsymbol{p=0.020}$}} |

*Note:* Red boldface in the estimates column marks asymmetric spread coefficients ($\hat{\beta}_+, \hat{\beta}_-$) and Wald tests significant at $p < 0.05$ (two-sided within-segment Newey–West HAC).

In `regime_2`, adding $(\ell_t^+, \ell_t^-)$ adds zero explanatory power ($\Delta\bar{R}^2 = -0.00011$, joint $p = 0.989$). In `regime_3`, the negative-spread slope $\hat{\beta}_- = +0.2227$ is statistically significant ($p = 0.025$; joint $p = 0.041$)—meaning stronger offshore CNH ($\ell_t < 0$) pulls $S_{t+1}^{CP}$ down—but the incremental fit gain is economically tiny ($\Delta\bar{R}^2 = +0.0020$, reducing residual SD by $0.06$ bps and leaving $\hat{\rho}(1)$ virtually unchanged at $+0.375$). In the post-`2023-06-28` sample, unconstrained OLS collapses $\hat{\beta}_{\mathrm{CL}}$ from $0.907$ to $0.032$ (and $R^2$ to $0.236$–$0.311$) because $S_t^{CP}$ is held nearly flat during the fixing defense while spot trades near the $+2\%$ band limit.

### 7.3 Static Residual Diagnostics: Within-Subperiod ($e_{t+1}^{\mathrm{stat}}$) vs. Mechanical Counterfactual ($e_{t+1}^{\mathrm{mech}}$)

Estimating the pooled `regime_2` baseline without an intercept ($c = 0$, $N = 733$) yields stable mechanical 2-pillar weights $\hat{\gamma}_{\mathrm{CL}} = 0.9038$ ($t = 50.96$) and $\hat{\gamma}_{\mathrm{NT}} = 0.7223$ ($t = 55.50$) with $R^2 = 0.95883$ and residual SD $= 5.536$ bps (`spread_results.json`, `static_ols.mechanical_regime2_formula`). Table 2 compares the resulting mechanical counterfactual residual $e_{t+1}^{\mathrm{mech}}$ against the within-subperiod static OLS residual $e_{t+1}^{\mathrm{stat}}$.

#### Table 2. Summary Diagnostics of Static CPR Residuals and Correlation with Bloomberg Consensus Surprise ($s_{t+1}$)

| Residual definition & group | $N$ | Mean (bps) | SD (bps) | RMSE (bps) | MAE (bps) | $\hat{\rho}(1)$ | $r(\text{BBG all})$ ($N$) | $r(\text{BBG excl. S8})$ ($N$) |
|------------------------------|----:|------:|-----:|------:|-----:|------:|-------------|------------------|
| **Within-subperiod static $e_{t+1}^{\mathrm{stat}}$** | | | | | | | | |
| All 9 segments | 1,532 | $0.00$ | 8.374 | 8.371 | 5.151 | +0.388 | +0.3255 (1,221) | +0.6465 (1,160) |
| `regime_2` (Segs. 1, 3, 5, 7, 9) | 733 | $0.00$ | 4.867 | 4.864 | 3.075 | +0.310 | +0.7167 (575) | +0.7167 (575) |
| `regime_3` (Segs. 2, 4, 6, 8) | 799 | $0.00$ | 10.621 | 10.615 | 7.057 | +0.402 | +0.3113 (646) | +0.6353 (585) |
| **Mechanical `regime_2` ($c=0$) $e_{t+1}^{\mathrm{mech}}$** | | | | | | | | |
| All 9 segments | 1,532 | $-6.93$ | 18.623 | 19.864 | 8.799 | +0.841 | **+0.8866** (1,221) | +0.7802 (1,160) |
| `regime_2` (Segs. 1, 3, 5, 7, 9) | 733 | $-1.08$ | 5.536 | 5.636 | 3.496 | +0.455 | +0.7150 (575) | +0.7150 (575) |
| `regime_3` (Segs. 2, 4, 6, 8) | 799 | $-12.29$ | 24.021 | 26.970 | 13.665 | +0.842 | **+0.8950** (646) | **+0.8503** (585) |
| Post (`2023-06-29`–`2024-08-14`) | 275 | $-117.80$ | 53.059 | 129.159 | 117.801 | +0.934 | **+0.9966** (275) | **+0.9966** (275) |

*Note:* `BBG` denotes Bloomberg consensus fixing surprise $s_{t+1} = \ln(\mathrm{CNYMUSD}_{t+1}) - \ln(\mathrm{FCCNYFIX}_{t+1})$; `S8` denotes Segment 8 (`2022-09-01`–`2022-12-04`).

The contrast between $e_{t+1}^{\mathrm{stat}}$ and $e_{t+1}^{\mathrm{mech}}$ is sharp. In `regime_2`, both series track Bloomberg consensus surprise equally well ($r \approx +0.716$). In `regime_3` and the post-`2023-06-28` fixing defense, however, $e_{t+1}^{\mathrm{stat}}$ absorbs the PBOC's average fixing bias into $\hat{c}_s$ and its policy response into reduced $\hat{\beta}_{\mathrm{CL}}$, dropping its full-overlap correlation with $s_{t+1}$ to $+0.311$. By contrast, holding the mechanical `regime_2` ($c = 0$) formula fixed preserves the full discretionary wedge: $e_{t+1}^{\mathrm{mech}}$ correlates with Bloomberg consensus surprise at **$r = +0.887$** across all 1,221 overlapping 9-segment days (including Segment 8), **$r = +0.895$** inside `regime_3`, and **$r = +0.9966$** during the `2023-06-29`–`2024-08-14` fixing-defense plateaus (mean $-117.8$ bps, $\hat{\rho}(1) = +0.934$).

### 7.4 Direct Regressions of the Discretionary Fixing Wedge on $(\ell_t^+, \ell_t^-)$

#### Table 3. Predictive Regressions of Static Residuals ($e_{t+1}^{\mathrm{stat}}$, $e_{t+1}^{\mathrm{mech}}$) and Bloomberg Surprise ($s_{t+1}$) on Day-$t$ $(\ell_t^+, \ell_t^-)$

| Dependent variable & sample | $N$ | $\hat{\beta}_+$ ($\ell_t^+$) | $\hat{\beta}_-$ ($\ell_t^-$) | Eq. $p$ ($\beta_+=\beta_-$) | Joint $p$ | $R^2$ |
|---------------------------|-----:|-----------------------|-----------------------|------:|------:|------:|
| Static $e_{t+1}^{\mathrm{stat}}$, All 9 segments | 1,532 | $+0.0207$ ($t=+0.64,\; p=0.524$) | $+0.0426$ ($t=+0.88,\; p=0.379$) | 0.739 | 0.437 | 0.0020 |
| Static $e_{t+1}^{\mathrm{stat}}$, `regime_2` | 733 | $+0.0090$ ($t=+0.39,\; p=0.700$) | $-0.0375$ ($t=-0.90,\; p=0.368$) | 0.350 | 0.638 | 0.0023 |
| Static $e_{t+1}^{\mathrm{stat}}$, `regime_3` | 799 | $+0.0274$ ($t=+0.53,\; p=0.594$) | \textcolor{sigred}{\textbf{$\boldsymbol{+0.1791}$ ($\boldsymbol{t=+2.06,\; p=0.040}$)}} | 0.172 | 0.069 | 0.0096 |
| Mechanical $e_{t+1}^{\mathrm{mech}}$, All 9 segments | 1,532 | \textcolor{sigred}{\textbf{$\boldsymbol{-0.3699}$ ($\boldsymbol{t=-2.20,\; p=0.028}$)}} | $-0.0195$ ($t=-0.22,\; p=0.828$) | 0.122 | \textcolor{sigred}{\textbf{$\boldsymbol{0.028}$}} | 0.0386 |
| Mechanical $e_{t+1}^{\mathrm{mech}}$, `regime_2` | 733 | $-0.0018$ ($t=-0.07,\; p=0.947$) | $+0.0002$ ($t=+0.00,\; p=0.997$) | 0.969 | 0.998 | 0.0000 |
| Mechanical $e_{t+1}^{\mathrm{mech}}$, `regime_3` | 799 | \textcolor{sigred}{\textbf{$\boldsymbol{-0.5989}$ ($\boldsymbol{t=-2.69,\; p=0.007}$)}} | $+0.1027$ ($t=+0.75,\; p=0.452$) | \textcolor{sigred}{\textbf{$\boldsymbol{0.021}$}} | \textcolor{sigred}{\textbf{$\boldsymbol{0.026}$}} | 0.0637 |
| Mechanical $e_{t+1}^{\mathrm{mech}}$, post (`2023-06-29`–`2024-08-14`) | 275 | \textcolor{sigred}{\textbf{$\boldsymbol{-2.1976}$ ($\boldsymbol{t=-5.14,\; p=2.8\times 10^{-7}}$)}} | $-5.2788$ ($t=-1.16,\; p=0.246$) | 0.502 | \textcolor{sigred}{\textbf{$\boldsymbol{6.7\times 10^{-7}}$}} | 0.2128 |
| Bloomberg $s_{t+1}$, 2018–2023 overlap | 1,221 | \textcolor{sigred}{\textbf{$\boldsymbol{-0.2857}$ ($\boldsymbol{t=-2.14,\; p=0.032}$)}} | $-0.0767$ ($t=-0.84,\; p=0.402$) | 0.289 | \textcolor{sigred}{\textbf{$\boldsymbol{0.008}$}} | 0.0389 |
| Bloomberg $s_{t+1}$, 2018–2023 excl. Seg. 8 | 1,160 | \textcolor{sigred}{\textbf{$\boldsymbol{-0.0922}$ ($\boldsymbol{t=-4.09,\; p=4.3\times 10^{-5}}$)}} | $+0.0018$ ($t=+0.06,\; p=0.952$) | \textcolor{sigred}{\textbf{$\boldsymbol{0.021}$}} | \textcolor{sigred}{\textbf{$\boldsymbol{0.0002}$}} | 0.0286 |
| Bloomberg $s_{t+1}$, post (`2023-06-29`–`2026-12-23`) | 848 | \textcolor{sigred}{\textbf{$\boldsymbol{-5.1391}$ ($\boldsymbol{t=-10.31,\; p<10^{-24}}$)}} | $-0.3380$ ($t=-0.42,\; p=0.672$) | \textcolor{sigred}{\textbf{$\boldsymbol{3.6\times 10^{-6}}$}} | \textcolor{sigred}{\textbf{$\boldsymbol{<10^{-25}}$}} | 0.3842 |

*Note:* Red boldface marks asymmetric spread coefficients ($\hat{\beta}_+, \hat{\beta}_-$) and Wald equality/joint tests significant at $p < 0.05$ (two-sided within-segment Newey–West HAC).

**Remark (Segment 8 and per-segment Bloomberg slopes):** Including Segment 8 (`2022-09-01`–`2022-12-04`, $N = 61$) triples the pooled 2018–2023 Bloomberg slope magnitude (`-0.0922` $\to$ `-0.2857`) while cutting $|t|$ in half (`-4.09` $\to$ `-2.14`) because Segment 8's $-52.3$ bp mean wedge generates $88.9\%$ of the pooled Newey–West HAC variance for $\hat{\beta}_+$ (adding segment fixed effects absorbs that level shift and yields $\hat{\beta}_+ = -0.1730,\; t = -2.83,\; p = 0.0047$). Estimated segment by segment, the negative $\ell_t^+$ effect on $s_{t+1}$ is concentrated in **Segment 4** (`regime_3`, $N = 520$: $\hat{\beta}_+ = -0.1004,\; t = -3.05,\; p = 0.0023$), **Segment 7** (`regime_2`, $N = 112$: $\hat{\beta}_+ = -0.0740,\; t = -2.39,\; p = 0.017$), and **Segment 8** (`regime_3`, $N = 61$: $\hat{\beta}_+ = -1.2124,\; t = -2.42,\; p = 0.015,\; R^2 = 0.204$), while Segments 3, 5, 6, and 9 are statistically null on $\ell_t^+$ ($p \ge 0.18$). Inside Segment 8 itself, two distinct sub-phases drive the result:

- **Sept–Oct 2022 (active fixing defense, $N = 37$):** Mean $\ell_t = +15.9$ bps and mean $s_{t+1} = -76.7$ bps (SD $32.7$ bps), with a noisy within-phase daily slope ($\mathrm{corr}(\ell_t^+, s_{t+1}) = -0.127,\; \hat{\beta}_+ = -0.32,\; p = 0.50$) because the PBOC kept $s_{t+1}$ deeply negative ($-70$ to $-120$ bps) even on moderate-spread days in September and an overnight USD drop briefly narrowed $s_{t+1}$ to $-8.2$ bps on `2022-10-27` despite $\ell_t = +45.3$ bps on `2022-10-26`.
- **Nov–Dec 2022 (Zero-COVID reopening unwind, $N = 24$):** Mean $\ell_t = +6.7$ bps and mean $s_{t+1} = -14.6$ bps (SD $26.4$ bps), with a steep negative slope ($\mathrm{corr}(\ell_t^+, s_{t+1}) = -0.727,\; \hat{\beta}_+ = -1.95,\; t = -3.45,\; p = 0.00056$) as the offshore–onshore spread $\ell_t$ fell from $+37.8$ bps on `2022-11-03` ($s_{t+1} = -81.4$ bps) to $-17.6$ bps on `2022-11-11` ($s_{t+1} = -0.6$ bps) and the PBOC unwound the fixing wedge in tandem.

**Economic conclusion:** Separating within-subperiod static residuals ($e_{t+1}^{\mathrm{stat}}$) from the mechanical counterfactual wedge ($e_{t+1}^{\mathrm{mech}}$) resolves the role of $\ell_t$ cleanly:

- **Within-subperiod static residuals ($e_{t+1}^{\mathrm{stat}}$):** Once each subperiod's intercept $\hat{c}_s$ and reduced CCF slopes absorb the average fixing defense, day-$t$ $\ell_t^+$ has **zero** remaining explanatory power ($\hat{\beta}_+ = +0.027,\; p = 0.594$ in `regime_3`; $R^2 < 0.01$ everywhere), leaving only the minor negative-spread effect ($\hat{\beta}_- = +0.179,\; p = 0.040$) already visible in Table 1.
- **Total discretionary wedge ($e_{t+1}^{\mathrm{mech}}$ and Bloomberg $s_{t+1}$):** Measured relative to the fixed mechanical 2-pillar rule ($c = 0$), day-$t$ offshore depreciation pressure ($\ell_t^+ > 0$) strongly predicts a **stronger-than-formula fixing on $t+1$** ($\hat{\beta}_+ < 0$) across `regime_3` ($\hat{\beta}_+ = -0.599,\; p = 0.007$, eq. $p = 0.021$, $R^2 = 6.4\%$), the post-`2023-06-28` pillar sample ($\hat{\beta}_+ = -2.198,\; p = 2.8\times 10^{-7}$, $R^2 = 21.3\%$), and the full post-`2023-06-28` Bloomberg consensus surprise ($\hat{\beta}_+ = -5.139,\; p < 10^{-24}$, eq. $p = 3.6\times 10^{-6}$, $R^2 = 38.4\%$), while `regime_2` is an exact null ($R^2 = 0.0000$). The asymmetric spread therefore belongs in an analysis of the **discretionary fixing wedge** ($e_{t+1}^{\mathrm{mech}}$ or $s_{t+1}$), not inside the mechanical CPR benchmark formula.

### 7.5 Subperiod Offshore–Onshore Spread and Static Intercepts

To assess market pressure objectively across regimes and subperiods, Table 4 compares the average day-$t$ offshore–onshore log spread $\bar{\ell}_s$ and share of $\ell_t > 0$ days against the baseline static OLS intercept $\hat{c}$ (`spread_results.json`, `static_ols.by_regime` / `by_subperiod` / `post_sample`) and the post-warm-up mean Bloomberg consensus surprise $s_k$ (`docs/cpr-deviation-replication.md`, Table 4).

#### Table 4. Offshore–Onshore Spread ($\ell_t$) vs. Static Baseline Intercept ($\hat{c}$) by Regime and Subperiod

| Sample | Regime | Dates | $N$ | Mean $\ell_t$ (bps) | SD $\ell_t$ (bps) | $\%(\ell_t > 0)$ | Baseline $\hat{c}$ (bps) | $\hat{c}$ HAC $t$ | Mean BBG $s_k$ (bps) |
|------------|----------|---------------------|----:|------:|-----:|------:|--------:|-------:|------:|
| **Pooled `regime_2`** | `regime_2` | Segs. 1, 3, 5, 7, 9 | 733 | $+3.13$ | 13.33 | 61.1% | \textcolor{sigred}{\textbf{$\boldsymbol{-1.09}$}} | \textcolor{sigred}{\textbf{$\boldsymbol{-3.05}$}} | — |
| **Pooled `regime_3`** | `regime_3` | Segs. 2, 4, 6, 8 | 799 | $+5.99$ | 12.76 | 69.0% | \textcolor{sigred}{\textbf{$\boldsymbol{-4.81}$}} | \textcolor{sigred}{\textbf{$\boldsymbol{-8.30}$}} | — |
| Seg. 1 | `regime_2` | `2017-02-20`–`2017-05-25` | 65 | $-9.48$ | 11.40 | 21.5% | \textcolor{sigred}{\textbf{$\boldsymbol{-3.87}$}} | \textcolor{sigred}{\textbf{$\boldsymbol{-4.62}$}} | — |
| Seg. 2 | `regime_3` | `2017-05-26`–`2018-01-08` | 153 | $+0.59$ | 12.75 | 61.4% | \textcolor{sigred}{\textbf{$\boldsymbol{-5.43}$}} | \textcolor{sigred}{\textbf{$\boldsymbol{-6.84}$}} | — |
| Seg. 3 | `regime_2` | `2018-01-09`–`2018-08-23` | 152 | $+2.34$ | 14.37 | 48.7% | $-0.18$ | $-0.29$ | $-2.58$ |
| Seg. 4 | `regime_3` | `2018-08-24`–`2020-10-26` | 520 | $+6.72$ | 12.71 | 67.1% | \textcolor{sigred}{\textbf{$\boldsymbol{-4.90}$}} | \textcolor{sigred}{\textbf{$\boldsymbol{-9.24}$}} | $-1.80$ |
| Seg. 5 | `regime_2` | `2020-10-27`–`2021-12-08` | 272 | $-1.53$ | 10.16 | 49.3% | \textcolor{sigred}{\textbf{$\boldsymbol{+0.74}$}} | \textcolor{sigred}{\textbf{$\boldsymbol{+4.48}$}} | $+0.80$ |
| Seg. 6 | `regime_3` | `2021-12-09`–`2022-03-17` | 65 | $+6.95$ | 7.06 | 83.1% | \textcolor{sigred}{\textbf{$\boldsymbol{+4.48}$}} | \textcolor{sigred}{\textbf{$\boldsymbol{+3.33}$}} | $+3.69$ |
| Seg. 7 | `regime_2` | `2022-03-18`–`2022-08-31` | 112 | $+15.60$ | 12.60 | 93.8% | $-1.12$ | $-1.27$ | $-1.85$ |
| Seg. 8 | `regime_3` | `2022-09-01`–`2022-12-04` | 61 | $+12.28$ | 13.49 | 88.5% | \textcolor{sigred}{\textbf{$\boldsymbol{-16.45}$}} | \textcolor{sigred}{\textbf{$\boldsymbol{-2.77}$}} | $-28.37$ |
| Seg. 9 | `regime_2` | `2022-12-05`–`2023-06-28` | 132 | $+9.27$ | 6.89 | 91.7% | \textcolor{sigred}{\textbf{$\boldsymbol{-3.16}$}} | \textcolor{sigred}{\textbf{$\boldsymbol{-5.59}$}} | $-1.09$ |
| Post (`regime_2`) | `regime_2` | `2023-06-29`–`2024-08-14` | 275 | $+14.98$ | 10.89 | 97.8% | \textcolor{sigred}{\textbf{$\boldsymbol{-4.79}$}} | \textcolor{sigred}{\textbf{$\boldsymbol{-2.90}$}} | — |

*Note:* Red boldface marks baseline static OLS intercepts $\hat{c}$ significant at $p < 0.05$ (two-sided within-segment Newey–West HAC). Mean BBG (Bloomberg) $s_k$ reports the post-warm-up overlap mean of Bloomberg consensus surprise from `docs/cpr-deviation-replication.md` Table 4 (Segments 3–9; `—` denotes pre-Bloomberg segments or pooled/post rows without an identical post-warm-up overlap figure).

Three empirical patterns stand out when market pressure is measured by $\bar{\ell}_s$:

- **Across regimes:** Pooled `regime_3` exhibits nearly double the average offshore–onshore spread of `regime_2` ($+5.99$ bps vs. $+3.13$ bps) alongside a substantially more negative baseline intercept ($-4.81$ bps vs. $-1.09$ bps).
- **Opposite signs across most subperiods:** Segments 3, 4, 7, 8, 9, and the post-`2023-06-28` sample all pair positive average offshore spreads ($\bar{\ell}_s > 0$, offshore depreciation pressure) with negative baseline intercepts ($\hat{c} < 0$, stronger-RMB fixing bias), while Segment 5 pairs a negative average spread ($\bar{\ell}_5 = -1.53$ bps) with a positive intercept ($\hat{c} = +0.74$ bps).
- **Two clear exceptions:** In **Segment 6** (`2021-12-09`–`2022-03-17`), offshore CNH traded *weaker* than onshore CNY ($\bar{\ell}_6 = +6.95$ bps, $83.1\%$ positive), yet the PBOC still set weaker fixings ($\hat{c} = +4.48$ bps, $s_k = +3.69$ bps — same sign as $\bar{\ell}_6$). In **2017**, Segment 1 had a strongly negative spread ($\bar{\ell}_1 = -9.48$ bps) alongside a negative intercept ($\hat{c} = -3.87$ bps), and Segment 2 had a near-zero average spread ($\bar{\ell}_2 = +0.59$ bps) alongside a strongly negative intercept ($\hat{c} = -5.43$ bps).

### 7.6 Near-Constant CPR Plateaus (`2022-09-01`–`2026-12-23`)

Figure 1 (`code/output/cnh_cny_cpr_spread/figures/cpr_2022_2026_plateaus.png`) plots realized $S_t^{CP}$, onshore spot $S_t^{\mathrm{CNY}}$, the $+2\%$ trading band ($1.02\,S_t^{CP}$), and the level Bloomberg fixing wedge ($S_t^{CP} - \mathrm{FCCNYFIX}_t$) from Segment 8 (`2022-09-01`) through `2026-12-23` ($N = 1{,}045$ fixing days).

![PBOC Central Parity Rate ($S_t^{CP}$), onshore spot ($S_t^{\mathrm{CNY}}$), $+2\%$ upper trading band ($1.02\,S_t^{CP}$), and Bloomberg fixing wedge ($S_t^{CP} - \mathrm{FCCNYFIX}_t$) across Segments 8–9 and 2023–2026, with shaded near-constant CPR plateaus `P1`–`P8`.](../code/output/cnh_cny_cpr_spread/figures/cpr_2022_2026_plateaus.png){width=98%}

#### Table 5. Detected Near-Constant CPR Plateaus (`2022-09-01`–`2026-12-23`, Centered 20-Day Range $\le 0.030$ RMB, $\ge 20$ Days)

| Plateau | Start | End | Fixing Days | Min $S_t^{CP}$ | Max $S_t^{CP}$ | Full-Spell Range (pips) | SD($\Delta S_t^{CP}$) (pips) | Mean Wedge $S_t^{CP}-\mathrm{FCCNYFIX}_t$ (pips) |
|---|---|---|---:|---:|---:|---:|---:|---:|
| **P1** | `2023-09-26` | `2023-11-06` | 24 | 7.1717 | 7.1798 | 81.0 | 19.0 | **$-1{,}289.4$** |
| **P2** | `2024-01-17` | `2024-08-09` | 137 | 7.0930 | 7.1460 | 530.0 | 26.4 | **$-1{,}134.6$** |
| **P3** | `2024-11-25` | `2025-03-21` | 78 | 7.1688 | 7.1996 | 308.0 | 35.5 | **$-978.6$** |
| P4 | `2025-04-18` | `2025-06-13` | 37 | 7.1772 | 7.2116 | 344.0 | 31.5 | $-291.8$ |
| P5 | `2025-06-26` | `2025-08-08` | 32 | 7.1345 | 7.1627 | 282.0 | 42.0 | $-253.7$ |
| P6 | `2025-09-08` | `2025-12-08` | 60 | 7.0733 | 7.1152 | 419.0 | 31.9 | $-193.7$ |
| **P7** | `2026-07-10` | `2026-09-03` | 40 | 6.7807 | 6.7990 | 183.0 | 25.1 | **$+384.7$** |
| **P8** | `2026-10-19` | `2026-12-23` | 48 | 6.7050 | 6.7208 | 158.0 | 17.7 | **$+356.8$** |

*Note:* Mean daily $|\Delta S_t^{CP}|$ is **$21.8$ pips** inside detected plateaus versus **$99.5$ pips** outside ($66.2$ pips overall). Segment 8 (`2022-09-01`–`2022-12-04`) displays a shorter precursor fixing defense (wedge reaching $-950$ pips before the sharp November reversal), Segment 9 (`2022-12-05`–`2023-06-28`) exhibits near-zero wedges with $S_t^{CP}$ tracking spot tightly, plateaus **P1–P3** capture the three major 2023–2025 depreciation-defense floors (spot pressed against $1.02\,S_t^{CP}$, mean wedge $-979$ to $-1{,}289$ pips), **P4–P6** capture gradual 2025 drift, and **P7–P8** capture 2026 appreciation-resistance plateaus (mean wedge $+357$ to $+385$ pips). Consequently, extending `CPR_deviation` past `2023-06-28` requires holding both the intercept ($c = 0$) and mechanical formula weights fixed (as in $e_{t+1}^{\mathrm{mech}}$, which achieves $r = +0.9966$ with Bloomberg surprise during P1–P2) or using Bloomberg consensus surprise $s_k$ directly.

---

## 8. Reproducibility Commands

From the repository root (`d:\RMB_AI`):

```powershell
# 1. Run CNY-CNH spread static estimation, counterfactual residuals & plateau pipeline
code\.venv\Scripts\python.exe code\scripts\pipeline\run_cnh_cny_spread.py

# 2. Regenerate the 2022-2026 CPR plateau figure
code\.venv\Scripts\python.exe code\scripts\report\plot_cpr_2022_2026_plateaus.py

# 3. Run unit & integration tests (from d:\RMB_AI\code)
.venv\Scripts\python.exe -m unittest discover -s test -v

# 4. Render this memo to PDF
$env:PATH = "$env:LOCALAPPDATA/Programs/Quarto/bin;C:/texlive/2025/bin/windows;$env:PATH"
quarto render docs/cnh_cny_effect_on_cpr.md --to pdf
```
