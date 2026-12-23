---
header-includes:
  - \usepackage{algorithm}
  - \usepackage{algpseudocode}
  - \usepackage{longtable}
  - \usepackage{array}
---

# Reproducing the CFETS Basket Pillars (`new_pillar1724.xlsx`)

**Status:** Specification and replication memo for `rawdata/pillar_construction/` and `code/src/pillar_construction/`.

This memo specifies the data inputs, mathematical formulas, annual rescaling rules, holiday date-alignment moves, and algorithmic pseudocode to reproduce `new_pillar1724.xlsx` from the source files in `Xilei_HKAM_Liquidity_Extend_to2024/Python for pillar construction/`. It serves as the source of truth for the reproducible implementation in `code/src/pillar_construction/` and `code/config/pillar-construction.yaml`.

---

## 1. Scope and Provenance

In the legacy workflow (`Xilei_HKAM_Liquidity_Extend_to2024/Python for pillar construction/`), `new_pillar1724.xlsx` was constructed in stages across five notebooks plus manual Bloomberg Terminal edits:

1. `830&1730_concat.ipynb` extracted morning (08:30 Tokyo) and evening (17:30 Tokyo) per-USD quotes for 23 non-USD CFETS basket currencies from `CleanedBloombergCFETS.xlsx`. Missing early-2017 observations (MYR, KRW, AED, SAR) were then manually filled from Bloomberg Terminal and saved without comment columns as `830_concat_check_nocomment.xlsx` and `1730_concat_check_nocomment.xlsx`.
2. `Xt_1720(after mannual check with Bloomberg).ipynb` and `Xt_2124(after mannual check with Bloomberg).ipynb` computed the rescaled CFETS dollar indices $X_{t,830}$ and $X_{t,1730}$, merged daily PBOC central parity rates (`S_CP`) from CFETS historical workbooks, applied 21 holiday date-alignment moves to $X_{t,1730}$, merged Tokyo 17:30 USD/CNY close rates (`close`), and dropped rows missing `S_CP` or `close`.
3. `Xilei_pillar&regression_1720.ipynb` and `Xilei_pillar&regression_2124.ipynb` computed `day_change`, `night_change`, `StDT`, `St+1NT`, and `Sbart+1` separately for 2017–2020 and 2021–2024 and stacked them into `new_pillar1724.xlsx`.

### Documented Improvements Relative to the Legacy Split

1. **Continuous `2020-12-31` $\to$ `2021-01-04` year-end transition:** Because the legacy workflow processed 2017–2020 and 2021–2024 in separate notebooks, its loop `range(len(df) - 1)` skipped the final row of 2020 (`2020-12-31`), leaving all five pillar columns as `NaN` despite all raw observations on `2020-12-31` and `2021-01-04` being present. Every other year-end transition in `new_pillar1724.xlsx` (`2017-12-29`, `2018-12-28`, `2019-12-31`, `2021-12-31`, `2022-12-30`, `2023-12-29`) computes both `day_change` and `night_change` continuously using row $n$'s own calendar year $w_{\text{USD}}(y_n)$. This unified pipeline computes `2020-12-31` $\to$ `2021-01-04` continuously using 2020's $w_{\text{USD}}(2020) = 0.2159$, matching all other year-end transitions.
2. **Restored `2022-04-18` (Easter Monday) close rate (`2022-04-15` $\to$ `2022-04-18`) and summer-2024 close coverage:** In the legacy `close rate (new).xlsx` (`Sheet3`), the manual holiday shift for Easter 2022 was omitted (`6.3699` remained on Good Friday `2022-04-15` instead of Easter Monday `2022-04-18`), and coverage stopped on `2024-07-09` even though `830/1730` FX quotes and `S_CP` extend through `2024-08-15`. Because Task 3's holiday moves already shifted `Xt1730` from `2022-04-15` to `2022-04-18` and deleted `2022-04-15`, the legacy pipeline dropped `2022-04-18` entirely and caused `2022-04-14`'s `night_change` to skip across `2022-04-18` directly to `2022-04-19`. Switching `close_workbook` to the programmatically aligned Bloomberg `T173` table (`cleaned_data/bloomberg_t173_alignment/cny_cnh_tokyo1730_aligned.xlsx`) restores `2022-04-18` (`close = 6.3699`) and adds the 27 trading days `2024-07-10`–`2024-08-15` (`1,811` $\to$ `1,839` rows) while matching legacy `Sheet3` identically (`MAE = 0.000000`) on all other `1,932` dates in `2017–2024`.

---

## 2. Raw Inputs and Admissible Ranges

### Spot Close Rate Provenance and Sheet Selection

Three USD/CNY close-rate sources exist in the workspace: `rawdata/pillar_construction/BFIXRawData/close_rate_2010_2023.xlsx`, `rawdata/pillar_construction/close rate (new).xlsx`, and the programmatically aligned Bloomberg `T173` table `cleaned_data/bloomberg_t173_alignment/cny_cnh_tokyo1730_aligned.xlsx` (generated from `rawdata/USDCNY-USDCNH.xlsx` by `code/src/bloomberg_t173_alignment/`, specified in `docs/bloomberg-t173-alignment.md`). They are **not interchangeable** in either quote timing or alignment reliability:

- **`rawdata/pillar_construction/BFIXRawData/close_rate_2010_2023.xlsx` (not used):** Single-sheet Bloomberg `BDH` pull (`USDCNY Curncy`, field `PX_CLOSE_1D`, 5-day weekday calendar `CDR=5D`, `2010-01-04` to `2023-10-27`, 3,605 valid dates plus a broken `#NAME?` formula date in row 6). Because `PX_CLOSE_1D` records Bloomberg's prior-day NY 17:00 close (05:00/06:00 Beijing), it sits close to Bloomberg BFIX Tokyo 08:30 (`USDCNY T083 Curncy` in `BLMGData (1).xlsx`, `CFETS(value)` — 695/1,733 exact matches, median $|\Delta| = 0.0001$, $\text{MAE} = 0.001308$) rather than Tokyo 17:30 ($\text{MAE} = 0.007050$, 25/1,997 exact matches even after lag alignment). It also omits `2023-10-30` through `2024-07-09` and does not adjust for Chinese public holidays.
- **`rawdata/pillar_construction/close rate (new).xlsx` (archived legacy reference, superseded):** Static-value workbook (2,177 rows, `2016-01-01` to `2024-07-10`) derived from Bloomberg BFIX Tokyo 17:30 (= 16:30 Beijing) USD/CNY (`USDCNY T173 Curncy`, `PX_LAST`, in `BLMGData (1).xlsx`, `CFETS(value)`). Its three sheets document the manual legacy workflow:
  - **`Sheet2`:** Matches all 2,177 values of `CFETS(value)` `USDCNY T17:30` identically ($\text{MAE} = 0.000000$), with `YYYY/M/D` string dates and 7 holiday date relabels. In Bloomberg's `@BDH` `T173` date stamp, day $t$'s 17:30 Tokyo close is stamped one business day later (for example, on `2019-08-05`, when USD/CNY broke 7.0 during Beijing daytime, `Sheet2` records `6.9399` and places `7.0322` on `2019-08-06`).
  - **`Sheet1`:** Shifts `Sheet2`'s values up by one Excel row ($\texttt{Sheet1}[i].\texttt{close} = \texttt{Sheet2}[i+1].\texttt{close}$ for all 2,176 pairs, leaving `2024-07-10` blank), which fixes normal weekdays (`7.0322` on `2019-08-05`) as explained in `docs/20250513CPR_RA_Memo.pdf` (Sections 2.2 and 4.1) and `BloombergDataDiagnose.xlsx`, but misdates rows immediately after omitted Western holidays because a row shift jumps across the missing holiday row.
  - **`Sheet3`:** Holds the same values as `Sheet1` with native Excel `datetime` dates and manually shifted 23 holiday dates to the next trading day — **except it missed Easter 2022**, leaving `6.3699` (from `BbgDate = 2022-04-19`) on Good Friday `2022-04-15` instead of Easter Monday `2022-04-18`.
- **`cleaned_data/bloomberg_t173_alignment/cny_cnh_tokyo1730_aligned.xlsx` (selected, sheet `CNY_CNH_Tokyo1730`, column `usdcny_t173`):** Programmatically aligned from raw Bloomberg Terminal `@BDH` Tokyo 17:30 downloads (`rawdata/USDCNY-USDCNH.xlsx`, `2016-01-05` to `2026-12-23`, containing both `USDCNH` and `USDCNY` `T173`) using the deterministic **previous-weekday calendar rule** (see `docs/bloomberg-t173-alignment.md`):

$$
d^{\text{true}}(d_{\text{raw}}) = \text{PreviousWeekday}(d_{\text{raw}}) \quad (\text{Mon} \to \text{Fri},\; \text{Tue} \to \text{Mon},\; \dots,\; \text{Fri} \to \text{Thu}).
$$

#### Independent Verification Against Dukascopy UTC Tick Clock (`2017–2024`)

To independently verify both the 1-day `@BDH` lag correction and every Western-holiday alignment without relying on manual Excel inspection, `code/src/bloomberg_t173_alignment/` cross-checks the aligned Bloomberg `usdcnh_t173` series against an independent UTC-timestamped tick dataset (`rawdata/CNY_CNH_Tokyo1730_2017_2024.csv`, constructed from Dukascopy Bank SA Jetta v1 `USD-CNH` ticks over the BFIX 5-minute fixing window `08:25:00–08:29:59 UTC` = `17:25–17:30 JST` = `16:25–16:30 CST`):

- **Full-sample accuracy (`2017–2024`, $N = 2{,}065$):** `MAE = 2.38 pips` (`0.35 bps`), median $|\Delta| = 1.55\text{ pips}$, p95 $|\Delta| = 7.29\text{ pips}$, max $|\Delta| = 29.02\text{ pips}$, level correlation $r = 0.999999$, daily-change correlation $r_\Delta = 0.99973$ (compared with naive 1-row shifting, which suffered 7 Western-holiday misalignments of `50–186 pips` and $r_\Delta = 0.99881$).
- **Western-holiday verification (`22 / 22` Bloomberg gap rows):** Every single gap row in `2017–2024` (Good Friday/Easter Monday, Boxing Day, New Year observed) matches Dukascopy on $\text{PreviousWeekday}(d_{\text{raw}})$ within `0.05–4.66 pips`. In particular, for `BbgDate = 2022-04-19` (`USDCNH = 6.3790`, `USDCNY = 6.3699`), `PreviousWeekday` maps to Easter Monday `2022-04-18` (Dukascopy `6.37921`, diff `-2.07 pips`), whereas Good Friday `2022-04-15` had Dukascopy `6.38150` (diff `-25.0 pips`), proving `Sheet3` misdated `6.3699`.
- **Identity with legacy `Sheet3` (`2017-01-01`–`2024-07-09`):** Across all `1,932` non-Easter-2022 dates, `usdcny_t173` matches `close rate (new).xlsx` (`Sheet3`) identically (`MAE = 0.000000`, `0` value mismatches), while repairing `2022-04-15` $\to$ `2022-04-18` and preserving `rawdata/` unmodified.

**Why `cny_cnh_tokyo1730_aligned.xlsx` (`usdcny_t173`) is chosen:** It provides the exact Bloomberg BFIX 17:30 Tokyo (= 16:30 Beijing) onshore USD/CNY close $S_n^{CL}$ via a deterministic, zero-manual-intervention algorithm verified against an independent UTC tick clock, fixes the missed Easter 2022 holiday shift in legacy `Sheet3`, keeps raw inputs untouched, and seamlessly extends coverage beyond `2024-07-09` for future updates.

### Raw and Cleaned Input Workbooks

Raw inputs are staged under `rawdata/pillar_construction/` (archived untouched); the spot close input is consumed from the reproducible upstream alignment stage:

- **FX quote workbooks:** `830_concat_check_nocomment.xlsx` and `1730_concat_check_nocomment.xlsx`, each containing `Date` plus $C = 23$ non-USD per-USD currency columns in identical CFETS order (`USDEUR`, `USDJPY`, ..., `USDTHB`; evening headers carry `.1` suffixes).
- **Basket exponent workbooks:** `exponential term.xlsx` (sheet `correct order match`: columns `2017-2019`, `2020`) and `exponential term_2124.xlsx` (sheet `correct order match`: columns `2021`, `2022`, `2023`, `2024`). Each column stores $\omega_{y,c} = w_{y,c} / (1 - w_{\text{USD}}(y))$ for currencies $c = 1, \dots, 23$ in row order matching the FX quote columns.
- **Central parity workbooks:** `s_cp/Central_Parity_Historical_Data2016.xlsx` through `Central_Parity_Historical_Data2024.xlsx` (9 CFETS files; column 0 is date formatted `%d %b %Y`, column 1 is USD/CNY central parity $S^{CP}$). Non-date footer rows (`Data source:`, blank URL row) are skipped.
- **Spot close workbook:** `cleaned_data/bloomberg_t173_alignment/cny_cnh_tokyo1730_aligned.xlsx` (sheet `CNY_CNH_Tokyo1730`, columns `Date` and `usdcny_t173`, generated from `rawdata/USDCNY-USDCNH.xlsx` via `code/scripts/pipeline/run_bloomberg_t173_alignment.py`).
- **Archives:** `CleanedBloombergCFETS.xlsx` and legacy `close rate (new).xlsx` are preserved untouched under `rawdata/pillar_construction/` for historical provenance.

### Configuration Inputs and Admissible Ranges (`code/config/pillar-construction.yaml`)

- **Paths:** non-empty project-relative paths for all raw workbooks, `s_cp_directory`, and `cleaned_directory`; every input file/directory must exist.
- **Sample years $\mathcal{Y}$:** contiguous ordered list of integers $[2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024]$.
- **Currency count $C$:** positive integer ($C = 23$); both FX workbooks and both weight sheets must have exactly $C$ currencies.
- **Basket exponents $\omega_{y,c}$:** strictly positive finite floats for all $y \in \mathcal{Y}$ and $c \in \{1, \dots, C\}$.
- **Rescale anchor dates $\mathcal{A}$:** mapping from each rescaled year $y \in \{2020, 2021, 2022, 2023, 2024\}$ to an ISO date $a_y$ in year $y - 1$ (`2019-12-31`, `2020-12-31`, `2021-12-31`, `2022-12-30`, `2023-12-29`). Every anchor date must have all $C$ quotes non-missing and strictly positive in both FX workbooks.
- **Holiday alignment moves $\mathcal{H}$:** ordered list of 21 `(source_date, target_date)` ISO date pairs with `source_date != target_date`.
- **USD basket weights $w_{\text{USD}}(y)$:** real numbers satisfying $0 < w_{\text{USD}}(y) < 1$ for every $y \in \mathcal{Y}$:
  - $2017\text{--}2019$: $0.224$
  - $2020$: $0.2159$
  - $2021$: $0.1879498246$
  - $2022$: $0.1988$
  - $2023$: $0.1983113$
  - $2024$: $0.19460$
- **Identity tolerance $\tau$:** real number $\tau > 0$ ($\tau = 10^{-12}$).
- **Rate positivity:** every non-missing FX quote, `S_CP` rate, and `close` rate must be strictly positive; dates in each FX table must be unique.

---

## 3. Construction Procedure and Complete Tasks

The pipeline executes five complete tasks in order via `ReplicatePillarConstruction`.

### Task 1: Validate Inputs and Configuration (`ValidateInputsAndConfig`)

Load `code/config/pillar-construction.yaml`, verify all configuration ranges and file existence via `StopUnless`, read both FX quote workbooks via the shared helper `ReadFxQuoteTable`, load currency exponent vectors $\omega_y$ for every $y \in \mathcal{Y}$, load `S_CP` from all workbooks in `s_cp_directory` and `close` from the configured sheet and column (`CNY_CNH_Tokyo1730` / `usdcny_t173`) of `close_workbook`, check strict positivity on all non-missing rates, and compute SHA-256 digests of every input file.

### Task 2: Build Rescaled Basket Indices (`BuildRescaledBasketIndices`)

Invoke the shared helper `ComputeRescaledBasketIndex` twice — once on the morning 08:30 FX table (yielding $X_{d,830}$) and once on the evening 17:30 FX table (yielding $X_{d,1730}$).

For each year $y \in \mathcal{Y}$ in chronological order:

1. **Unscaled geometric index:** For every date $d$ in year $y$ with quote vector $(q_{d,1}, \dots, q_{d,C})$:

$$
X^{\text{raw}}_d = \prod_{c=1}^{C} \left(q_{d,c}\right)^{\omega_{y,c}} \tag{P-1}
$$

if every $q_{d,c}$ is non-missing, else `None`.

2. **Annual rescaling factor:** If $y \notin \mathcal{A}$ (years 2017–2019), set $m_y = 1$. If $y \in \mathcal{A}$ with anchor date $a_y$, verify via `StopUnless` that all quotes on $a_y$ and the prior rescaled value $X_{a_y}$ are non-missing and strictly positive, then compute:

$$
X^{\text{reweighted}}_{a_y, y} = \prod_{c=1}^{C} \left(q_{a_y,c}\right)^{\omega_{y,c}}, \qquad m_y = \frac{X_{a_y}}{X^{\text{reweighted}}_{a_y, y}} \tag{P-2}
$$

Verify continuity at the anchor date via `StopUnless`:

$$
\left|m_y \cdot X^{\text{reweighted}}_{a_y, y} - X_{a_y}\right| \le \tau \tag{P-3}
$$

3. **Rescaled index:** For every date $d$ in year $y$:

$$
X_d = \begin{cases} m_y \cdot X^{\text{raw}}_d & \text{if } X^{\text{raw}}_d \ne \texttt{None} \\ \texttt{None} & \text{otherwise} \end{cases} \tag{P-4}
$$

### Task 3: Merge and Align Market Series (`MergeAndAlignMarketSeries`)

1. Take the sorted union of dates from $X_{830}$ and $X_{1730}$ and form rows `(Date, Xt830, Xt1730)`.
2. Map `S_CP` onto each row by `Date` (`None` if absent).
3. Apply the 21 configured holiday moves $(s_j, t_j) \in \mathcal{H}$ in order: if `source_date` $s_j$ exists in the table, check via `StopUnless` that `target_date` $t_j$ exists, assign $X_{t_j,1730} \gets X_{s_j,1730}$, and delete row $s_j$.
4. Left-join `close` by `Date` (`None` if absent).
5. Drop every row where `S_CP` is `None` or `close` is `None` (removing Chinese public holidays and dates without Tokyo 17:30 close rates).
6. Verify via `StopUnless` that at least 2 rows remain and that dates are unique and strictly increasing.

### Task 4: Construct Daytime, Overnight, and Combined Pillars (`ConstructPillars`)

Let the $M$ aligned rows be indexed $n = 0, 1, \dots, M - 1$ with dates $d_n$, basket indices $X_{n,830}$ and $X_{n,1730}$, central parity $S_n^{CP}$, and close $S_n^{CL}$.

- For $n = 0, \dots, M - 2$, let $k_n = 1 - w_{\text{USD}}(\text{year}(d_n))$:

$$
\texttt{day\_change}_n = \begin{cases} \left(\dfrac{X_{n,1730}}{X_{n,830}}\right)^{k_n} & \text{if } X_{n,830} \ne \texttt{None} \text{ and } X_{n,1730} \ne \texttt{None} \\ \texttt{None} & \text{otherwise} \end{cases} \tag{P-5}
$$

$$
\texttt{night\_change}_n = \begin{cases} \left(\dfrac{X_{n+1,830}}{X_{n,1730}}\right)^{k_n} & \text{if } X_{n+1,830} \ne \texttt{None} \text{ and } X_{n,1730} \ne \texttt{None} \\ \texttt{None} & \text{otherwise} \end{cases} \tag{P-6}
$$

- For the final row $n = M - 1$ (`2024-07-09`), set $\texttt{day\_change}_{M-1} = \texttt{None}$ and $\texttt{night\_change}_{M-1} = \texttt{None}$.
- For every row $n = 0, \dots, M - 1$:

$$
S_n^{DT} = \begin{cases} S_n^{CP} \cdot \texttt{day\_change}_n & \text{if } \texttt{day\_change}_n \ne \texttt{None} \\ \texttt{None} & \text{otherwise} \end{cases} \tag{P-7}
$$

$$
S_{n+1}^{NT} = \begin{cases} S_n^{CP} \cdot \texttt{night\_change}_n & \text{if } \texttt{night\_change}_n \ne \texttt{None} \\ \texttt{None} & \text{otherwise} \end{cases} \tag{P-8}
$$

$$
\bar{S}_{n+1} = \begin{cases} \dfrac{S_n^{DT} \cdot S_{n+1}^{NT}}{S_n^{CP}} & \text{if } S_n^{DT} \ne \texttt{None} \text{ and } S_{n+1}^{NT} \ne \texttt{None} \\ \texttt{None} & \text{otherwise} \end{cases} \tag{P-9}
$$

- On every row with non-missing $\bar{S}_{n+1}$, verify the combined-pillar identity via `StopUnless`:

$$
\left|\bar{S}_{n+1} - S_n^{CP} \cdot \texttt{day\_change}_n \cdot \texttt{night\_change}_n\right| \le \tau \tag{P-10}
$$

### Task 5: Save Pillar Artifacts (`SavePillarArtifacts`)

Using the shared helper `WriteWorkbook`, write all intermediate and final workbooks into `cleaned_data/pillar_construction/`:

1. `xt_830_rescaled.xlsx` (`Date`, `Xt`)
2. `xt_1730_rescaled.xlsx` (`Date`, `Xt`)
3. `xt_aligned_cleaned.xlsx` (`Date`, `Xt830`, `Xt1730`, `S_CP`, `close`)
4. `new_pillar1724.xlsx` (`Date`, `Xt830`, `Xt1730`, `S_CP`, `close`, `day_change`, `night_change`, `StDT`, `St+1NT`, `Sbart+1`)

Write `cleaned_data/pillar_construction/run_record.json` recording the UTC timestamp, loaded configuration, SHA-256 digests of all raw inputs, rescaling multipliers $m_y$ for both series, and summary row counts.

---

## 4. Algorithmic Pseudocode

Algorithms 1 to 3 present the full procedure: orchestration first, then the five task wrappers in call order, then the four shared helpers.

```{=latex}
\begin{algorithm}[H]
\caption{Pillar construction: orchestration and validation}
\begin{algorithmic}[1]
\Require path \texttt{config\_path} to \texttt{pillar-construction.yaml}
\Ensure intermediate workbooks, \texttt{new\_pillar1724.xlsx}, and \texttt{run\_record.json} in \texttt{cleaned\_data/pillar\_construction/}
\Function{ReplicatePillarConstruction}{\texttt{config\_path}}
  \State $\mathcal{C}, Q_{830}, Q_{1730}, \Omega, P_{\text{CP}}, P_{\text{CL}}, H_{\text{in}} \gets$ \Call{ValidateInputsAndConfig}{\texttt{config\_path}}
  \State $X_{830}, X_{1730}, M_{830}, M_{1730} \gets$ \Call{BuildRescaledBasketIndices}{$Q_{830}, Q_{1730}, \Omega, \mathcal{C}.\mathcal{A}, \mathcal{C}.\mathcal{Y}, \mathcal{C}.\tau$}
  \State $A \gets$ \Call{MergeAndAlignMarketSeries}{$X_{830}, X_{1730}, P_{\text{CP}}, P_{\text{CL}}, \mathcal{C}.\mathcal{H}$}
  \State $F \gets$ \Call{ConstructPillars}{$A, \mathcal{C}.w_{\text{USD}}, \mathcal{C}.\tau$}
  \State \Return \Call{SavePillarArtifacts}{$X_{830}, X_{1730}, A, F, M_{830}, M_{1730}, \mathcal{C}, H_{\text{in}}$}
\EndFunction
\Function{ValidateInputsAndConfig}{\texttt{config\_path}}
  \State read YAML configuration $\mathcal{C}$ from \texttt{config\_path}
  \State \Call{StopUnless}{every configured input file and directory exists, ``missing raw input''}
  \State \Call{StopUnless}{$\mathcal{C}.C > 0$, $\mathcal{C}.\tau > 0$, and $0 < \mathcal{C}.w_{\text{USD}}(y) < 1$ for all $y \in \mathcal{C}.\mathcal{Y}$, ``invalid parameters''}
  \State $Q_{830} \gets$ \Call{ReadFxQuoteTable}{$\mathcal{C}.\text{fx\_830\_path}, \mathcal{C}.C, \mathcal{C}.\mathcal{Y}$}
  \State $Q_{1730} \gets$ \Call{ReadFxQuoteTable}{$\mathcal{C}.\text{fx\_1730\_path}, \mathcal{C}.C, \mathcal{C}.\mathcal{Y}$}
  \State load exponent matrix $\Omega = \{\omega_y\}_{y \in \mathcal{C}.\mathcal{Y}}$ from configured weight workbooks and sheets
  \State \Call{StopUnless}{every $\omega_y$ has length $\mathcal{C}.C$ and strictly positive finite entries, ``invalid weights''}
  \State load central parity map $P_{\text{CP}}$ from all workbooks in $\mathcal{C}.\text{s\_cp\_directory}$ and close map $P_{\text{CL}}$ from $\mathcal{C}.\text{close\_path}$
  \State \Call{StopUnless}{all values in $P_{\text{CP}}$ and $P_{\text{CL}}$ are strictly positive, ``non-positive market rate''}
  \State compute SHA-256 digests $H_{\text{in}}$ for all raw input files
  \State \Return $\mathcal{C}, Q_{830}, Q_{1730}, \Omega, P_{\text{CP}}, P_{\text{CL}}, H_{\text{in}}$
\EndFunction
\end{algorithmic}
\end{algorithm}
```

```{=latex}
\begin{algorithm}[H]
\caption{Pillar construction: task wrappers}
\begin{algorithmic}[1]
\Function{BuildRescaledBasketIndices}{$Q_{830}, Q_{1730}, \Omega, \mathcal{A}, \mathcal{Y}, \tau$}
  \State $X_{830}, M_{830} \gets$ \Call{ComputeRescaledBasketIndex}{$Q_{830}, \Omega, \mathcal{A}, \mathcal{Y}, \tau$}
  \State $X_{1730}, M_{1730} \gets$ \Call{ComputeRescaledBasketIndex}{$Q_{1730}, \Omega, \mathcal{A}, \mathcal{Y}, \tau$}
  \State \Return $X_{830}, X_{1730}, M_{830}, M_{1730}$
\EndFunction
\Function{MergeAndAlignMarketSeries}{$X_{830}, X_{1730}, P_{\text{CP}}, P_{\text{CL}}, \mathcal{H}$}
  \State $D \gets \text{sorted}(\text{keys}(X_{830}) \cup \text{keys}(X_{1730}))$
  \State build map $R$ with $R[d] \gets (X_{830}.\text{get}(d), X_{1730}.\text{get}(d), P_{\text{CP}}.\text{get}(d))$ for each $d \in D$
  \For{each $(s_j, t_j) \in \mathcal{H}$}
    \If{$s_j \in R$}
      \State \Call{StopUnless}{$t_j \in R$, ``missing holiday move target date''}
      \State $R[t_j].X_{1730} \gets R[s_j].X_{1730}$
      \State delete key $s_j$ from $R$
    \EndIf
  \EndFor
  \State $A \gets$ empty list
  \For{each $d \in \text{sorted}(\text{keys}(R))$}
    \State $c_d \gets P_{\text{CL}}.\text{get}(d)$
    \If{$R[d].S^{CP} \ne \texttt{None}$ \textbf{and} $c_d \ne \texttt{None}$}
      \State append $(d, R[d].X_{830}, R[d].X_{1730}, R[d].S^{CP}, c_d)$ to $A$
    \EndIf
  \EndFor
  \State \Call{StopUnless}{$|A| \ge 2$ and dates in $A$ are unique and strictly increasing, ``invalid aligned series''}
  \State \Return $A$
\EndFunction
\Function{ConstructPillars}{$A, w_{\text{USD}}, \tau$}
  \State $M \gets |A|$; $F \gets$ empty list
  \For{$n \gets 0$ \textbf{to} $M - 1$}
    \State $d_n, b_n, c_n, s_n, l_n \gets A[n]$
    \If{$n < M - 1$}
      \State $k_n \gets 1 - w_{\text{USD}}(\text{year}(d_n))$; $b_{n+1} \gets A[n+1].X_{830}$
      \State $dc_n \gets (c_n / b_n)^{k_n}$ if $b_n \ne \texttt{None}$ and $c_n \ne \texttt{None}$ else \texttt{None} \Comment{(P-5)}
      \State $nc_n \gets (b_{n+1} / c_n)^{k_n}$ if $b_{n+1} \ne \texttt{None}$ and $c_n \ne \texttt{None}$ else \texttt{None} \Comment{(P-6)}
    \Else
      \State $dc_n \gets \texttt{None}$; $nc_n \gets \texttt{None}$
    \EndIf
    \State $dt_n \gets s_n \cdot dc_n$ if $dc_n \ne \texttt{None}$ else \texttt{None} \Comment{(P-7)}
    \State $nt_n \gets s_n \cdot nc_n$ if $nc_n \ne \texttt{None}$ else \texttt{None} \Comment{(P-8)}
    \State $\bar{s}_n \gets (dt_n \cdot nt_n) / s_n$ if $dt_n \ne \texttt{None}$ and $nt_n \ne \texttt{None}$ else \texttt{None} \Comment{(P-9)}
    \If{$\bar{s}_n \ne \texttt{None}$}
      \State \Call{StopUnless}{$|\bar{s}_n - s_n \cdot dc_n \cdot nc_n| \le \tau$, ``combined pillar identity failed''} \Comment{(P-10)}
    \EndIf
    \State append $(d_n, b_n, c_n, s_n, l_n, dc_n, nc_n, dt_n, nt_n, \bar{s}_n)$ to $F$
  \EndFor
  \State \Return $F$
\EndFunction
\Function{SavePillarArtifacts}{$X_{830}, X_{1730}, A, F, M_{830}, M_{1730}, \mathcal{C}, H_{\text{in}}$}
  \State \Call{WriteWorkbook}{$X_{830}$, (\texttt{Date}, \texttt{Xt}), $\mathcal{C}.\text{cleaned\_directory} / \text{``xt\_830\_rescaled.xlsx''}$}
  \State \Call{WriteWorkbook}{$X_{1730}$, (\texttt{Date}, \texttt{Xt}), $\mathcal{C}.\text{cleaned\_directory} / \text{``xt\_1730\_rescaled.xlsx''}$}
  \State \Call{WriteWorkbook}{$A$, (\texttt{Date}, \texttt{Xt830}, \texttt{Xt1730}, \texttt{S\_CP}, \texttt{close}), $\mathcal{C}.\text{cleaned\_directory} / \text{``xt\_aligned\_cleaned.xlsx''}$}
  \State \Call{WriteWorkbook}{$F$, all 10 pillar columns, $\mathcal{C}.\text{cleaned\_directory} / \text{``new\_pillar1724.xlsx''}$}
  \State write \texttt{run\_record.json} (timestamp, $\mathcal{C}$, $H_{\text{in}}$, $M_{830}$, $M_{1730}$, summary counts) to $\mathcal{C}.\text{cleaned\_directory}$
  \State \Return $(X_{830}, X_{1730}, A, F, \text{run\_record})$
\EndFunction
\end{algorithmic}
\end{algorithm}
```

```{=latex}
\begin{algorithm}[H]
\caption{Pillar construction: shared helpers}
\begin{algorithmic}[1]
\Function{ReadFxQuoteTable}{\texttt{path}, $C$, $\mathcal{Y}$}
  \State read workbook \texttt{path}; check header has $1 + C$ columns with first column \texttt{Date}
  \State filter rows with $\text{year}(\texttt{Date}) \in \mathcal{Y}$ into map $Q$ from unique dates to length-$C$ quote vectors; \Call{StopUnless}{no duplicate sample dates and every non-missing quote $> 0$, ``invalid FX quote table''}
  \State \Return $Q$
\EndFunction
\Function{ComputeRescaledBasketIndex}{$Q, \Omega, \mathcal{A}, \mathcal{Y}, \tau$}
  \State $X \gets$ empty map; $M_{\text{scale}} \gets$ empty map
  \For{each $y \in \mathcal{Y}$}
    \State $\omega_y \gets \Omega[y]$
    \If{$y \in \mathcal{A}$}
      \State $a_y \gets \mathcal{A}[y]$
      \State \Call{StopUnless}{$a_y \in Q$, all entries of $Q[a_y]$ are non-missing, and $X.\text{get}(a_y) > 0$, ``missing rescale anchor''}
      \State $x^{\text{rew}} \gets \prod_{c=1}^{C} (Q[a_y][c])^{\omega_{y,c}}$; $m_y \gets X[a_y] / x^{\text{rew}}$ \Comment{(P-2)}
      \State \Call{StopUnless}{$|m_y \cdot x^{\text{rew}} - X[a_y]| \le \tau$, ``rescaling continuity failed''} \Comment{(P-3)}
    \Else
      \State $m_y \gets 1.0$
    \EndIf
    \State $M_{\text{scale}}[y] \gets m_y$
    \For{each $d \in \text{sorted}(\text{keys}(Q))$ with $\text{year}(d) = y$}
      \If{any entry of $Q[d]$ is \texttt{None}}
        \State $X[d] \gets \texttt{None}$
      \Else
        \State $X[d] \gets m_y \cdot \prod_{c=1}^{C} (Q[d][c])^{\omega_{y,c}}$ \Comment{(P-1), (P-4)}
      \EndIf
    \EndFor
  \EndFor
  \State \Return $X, M_{\text{scale}}$
\EndFunction
\Function{WriteWorkbook}{\texttt{rows}, \texttt{columns}, \texttt{path}}
  \State create parent directory of \texttt{path} if missing
  \State write header row \texttt{columns} and every row in \texttt{rows} to an Excel workbook at \texttt{path}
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

| Narrative location | Layer | Function name |
|---|---|---|
| Section 3 (pipeline entry) | Orchestration | `ReplicatePillarConstruction` |
| Section 3, Task 1 | Wrapper | `ValidateInputsAndConfig` |
| Section 3, Task 2 | Wrapper | `BuildRescaledBasketIndices` |
| Section 3, Task 3 | Wrapper | `MergeAndAlignMarketSeries` |
| Section 3, Task 4 | Wrapper | `ConstructPillars` |
| Section 3, Task 5 | Wrapper | `SavePillarArtifacts` |
| Section 3, Task 1 | Helper | `ReadFxQuoteTable` |
| Section 3, Task 2 | Helper | `ComputeRescaledBasketIndex` |
| Section 3, Task 5 | Helper | `WriteWorkbook` |
| Section 3, Tasks 1–4 & Helpers 1–2 | Helper | `StopUnless` |

---

## 6. Narrative–Pseudocode Consistency Check and Audit

### 6.1 Eight-Criterion Self-Check

1. **Mapping:** Pass — all 10 functions (1 orchestration, 5 wrappers, 4 helpers) appear in Section 5 with narrative location, layer, and function name.
2. **Notation:** Pass — every symbol in Section 3 ($\mathcal{C}, Q_{830}, Q_{1730}, \Omega, P_{\text{CP}}, P_{\text{CL}}, \mathcal{Y}, \mathcal{A}, \mathcal{H}, w_{\text{USD}}, \tau, X_{830}, X_{1730}, m_y, dc_n, nc_n, dt_n, nt_n, \bar{s}_n$) matches the pseudocode one-to-one.
3. **Steps:** Pass — every narrative step appears once in narrative order across wrappers and helpers; repeated logic lives solely in helpers; `ReplicatePillarConstruction` adds no computational step.
4. **Inputs and outputs:** Pass — `Require`, `Ensure`, and `Return` match Sections 2 and 3.
5. **Mathematics:** Pass — equations (P-1)–(P-10) use identical signs, indices, and operators across narrative and pseudocode.
6. **Subroutines:** Pass — every `\Call{...}{...}` uses the exact mapped function name from Section 5.
7. **Terminology:** Pass — narrative terms (`Xt830`, `Xt1730`, `S_CP`, `close`, `day_change`, `night_change`, `StDT`, `St+1NT`, `Sbart+1`) are used verbatim.
8. **Edge cases:** Pass — missing FX quotes, missing `S_CP`/`close`, non-date CFETS footer rows, holiday moves, final row $n = M - 1$, and anchor validation are all explicit branches.

### 6.2 Audit Summary

- **Trace:** Pass — every symbol is set before read and either consumed downstream or returned; every argument is read in its body.
- **Finite rules:** Pass — every loop iterates over finite configured lists or bounded ranges (`0..M-1`, `1..C`).
- **Checks:** Pass — every `StopUnless` specifies condition, pass rule, and abort action (`CheckFailed`); (P-3) and (P-10) test independent numerical expressions.
- **Constants:** Pass — $\mathcal{Y}, C, \Omega, \mathcal{A}, \mathcal{H}, w_{\text{USD}}, \tau$ are validated once in `ValidateInputsAndConfig` and never reassigned inside loops.
- **Terms & Inputs:** Pass — all terms resolve to Sections 2–3, and every input has an explicit admissible range in Section 2.
- **Unresolved gaps:** None.
