---
header-includes:
  - \usepackage{algorithm}
  - \usepackage{algpseudocode}
  - \usepackage{longtable}
  - \usepackage{array}
---

# Bloomberg Tokyo 17:30 (`T173`) Calendar Alignment and Verification

**Status:** Specification and reproducible pipeline for `code/src/bloomberg_t173_alignment/` and `code/config/bloomberg-t173-alignment.yaml`.

This memo specifies the deterministic calendar-alignment rule that repairs Bloomberg `@BDH` Excel date-stamp lag on Tokyo 17:30 (`16:30` Beijing / `08:30` UTC) BFIX FX series, verifies the alignment against an independent UTC-timestamped tick clock (Dukascopy Jetta v1 `USD/CNH` 5-minute TWAP), and generates canonical aligned datasets under `cleaned_data/bloomberg_t173_alignment/`.

---

## 1. Problem and Alignment Principle

When Bloomberg BFIX Tokyo 17:30 quotes (`* T173 Curncy`, `PX_LAST`) are downloaded via Bloomberg Excel `@BDH`, each quote realized on Tokyo/Beijing trading day $d$ is stamped onto the following calendar business day in the Excel sheet (`BbgDate`).

A naive **1-row upward shift** ($\text{row}[i-1].\text{Date}$) fails whenever Bloomberg omits a Western holiday row (such as Good Friday, Easter Monday, Boxing Day, or New Year's Day observed): shifting by row index jumps across the omitted holiday and places Tuesday's or Monday's quote onto Friday.

Instead, every raw Bloomberg `@BDH` `T173` date $d_{\text{raw}}$ maps deterministically to its true Tokyo/Beijing realization date via the **previous-weekday rule**:

$$
d^{\text{true}}(d_{\text{raw}}) = \begin{cases}
d_{\text{raw}} - 3\text{ days} & \text{if } \text{weekday}(d_{\text{raw}}) = \text{Monday}, \\
d_{\text{raw}} - 2\text{ days} & \text{if } \text{weekday}(d_{\text{raw}}) = \text{Sunday}, \\
d_{\text{raw}} - 1\text{ day}  & \text{otherwise.}
\end{cases} \tag{A-1}
$$

Equivalently, $\text{PreviousWeekday}(d_{\text{raw}})$ steps back one calendar day and continues stepping back while the date falls on Saturday or Sunday (so Mon $\to$ Fri, Tue $\to$ Mon, Wed $\to$ Tue, Thu $\to$ Wed, Fri $\to$ Thu).

For a series sorted strictly by raw Bloomberg dates $d_0 < d_1 < \dots < d_{N-1}$, row $i \ge 1$ is a **Bloomberg calendar gap (holiday) row** iff:

$$
d^{\text{true}}(d_i) \ne d_{i-1}. \tag{A-2}
$$

No values are forward-filled across holidays or missing dates.

---

## 2. Inputs, Configuration, and Admissible Ranges (`code/config/bloomberg-t173-alignment.yaml`)

- **Paths:**
  - `paths.source_workbook`: non-empty project-relative path to an existing Bloomberg `@BDH` Excel workbook (`../rawdata/USDCNY-USDCNH.xlsx`).
  - `paths.cleaned_directory`: non-empty project-relative directory for canonical outputs (`../cleaned_data/bloomberg_t173_alignment`).
  - `paths.reference_clock_csv`: optional project-relative path (`None` or existing CSV file; `../rawdata/CNY_CNH_Tokyo1730_2017_2024.csv`).
- **Source workbook specification (`source`):**
  - `sheet_name`: non-empty string naming a sheet present in `source_workbook` (`"cnycnh exchange rate"`).
  - `header_row`: integer $\ge 0$ (`0`).
- **Series specifications (`series`, $\mathcal{S} = [s_1, \dots, s_K]$, $K \ge 1$):**
  - Each entry $s_k$ has unique non-empty string `name`, integer `date_column` $\ge 0$, and integer `value_column` $\ge 0$ with `date_column != value_column`.
  - Default configuration aligns two series: `usdcnh_t173` `(0, 1)` and `usdcny_t173` `(2, 3)`.
- **Spread specification (`spread`, optional `None` or mapping):**
  - When non-null: `offshore_series` and `onshore_series` must both belong to $\mathcal{S}$ and be distinct (`usdcnh_t173`, `usdcny_t173`).
- **Reference-clock verification (`verification`, required iff `paths.reference_clock_csv` is non-null):**
  - `series_name`: member of $\mathcal{S}$ (`"usdcnh_t173"`).
  - `reference_date_column`, `reference_value_column`: non-empty column names present in `reference_clock_csv` (`"Date"`, `"usdcnh_t173_twap5m_mid"`).
  - `start_date`, `end_date`: ISO dates satisfying `start_date <= end_date` (`2017-01-01`, `2024-12-31`).
  - Thresholds: `max_mae_pips > 0` (`3.5`), `max_abs_diff_pips > 0` (`35.0`), `max_holiday_gap_diff_pips > 0` (`10.0`), and `min_daily_change_corr` satisfying $0 < \text{min\_daily\_change\_corr} < 1$ (`0.999`).
- **Output filenames (`output`):**
  - `csv_filename`, `xlsx_filename`, `sheet_name`: non-empty strings (`"cny_cnh_tokyo1730_aligned.csv"`, `"cny_cnh_tokyo1730_aligned.xlsx"`, `"CNY_CNH_Tokyo1730"`).
- **Data validity rules:**
  - Non-date cells in `date_column` (such as Bloomberg `@BDH` `#NAME?` formula artifacts or trailing blank rows) are explicitly counted and skipped into `skipped_non_date_rows`.
  - On every row with a valid raw date: if the value cell is blank, the row is skipped; if non-blank, it must parse to a finite strictly positive float ($v > 0$), else abort via `StopUnless`.
  - Raw dates within each series must be unique, and aligned dates $d^{\text{true}}(d_{\text{raw}})$ must be unique and strictly increasing.

---

## 3. Construction Procedure and Complete Tasks

The pipeline executes five complete tasks in order via `ReplicateBloombergT173Alignment`.

### Task 1: Validate Alignment Config (`ValidateAlignmentConfig`)

Load `code/config/bloomberg-t173-alignment.yaml`, verify all required sections, path existence, series specs, spread names, and verification thresholds via `StopUnless`, and compute SHA-256 hashes $H_{\text{in}}$ of `source_workbook` and (when configured) `reference_clock_csv`.

### Task 2: Align Configured Series (`AlignConfiguredSeries`)

Read rows from `source_workbook[sheet_name]` after `header_row`. For each configured series $s_k \in \mathcal{S}$:

1. Scan data rows `(raw_date, raw_value)`: skip and record rows where `raw_date` is blank or not a valid date (for example `#NAME?`); skip rows where `raw_value` is blank; otherwise parse `raw_value` as float and verify $v > 0$ via `StopUnless`.
2. Verify all raw dates in $s_k$ are unique and sort pairs ascending as $(d_0, v_0), \dots, (d_{N-1}, v_{N-1})$.
3. For each $(d_i, v_i)$, compute the aligned date $d_i^{\text{true}} \gets \text{PreviousWeekday}(d_i)$ per (A-1). Verify aligned dates are unique and strictly increasing via `StopUnless`, storing $A[s_k.\text{name}][d_i^{\text{true}}] \gets v_i$.
4. For each $i \in \{1, \dots, N-1\}$, if $\text{PreviousWeekday}(d_i) \ne d_{i-1}$ per (A-2), record the gap tuple $(d_i, d_{i-1}, d_i^{\text{true}}, v_i)$ in $G[s_k.\text{name}]$.

### Task 3: Verify Against Reference Clock (`VerifyAgainstReferenceClock`)

If `reference_clock_csv` is `None`, return `None`. Otherwise:

1. Read `(Date, reference_value)` from `reference_clock_csv`, filtering to positive values within `[start_date, end_date]` into map $R_{\text{ref}}$.
2. Intersect dates $O = \text{sorted}(\{d \in A[\text{series\_name}] \cap R_{\text{ref}} : \text{start\_date} \le d \le \text{end\_date}\})$ and require $|O| \ge 2$.
3. On each $d \in O$, compute pip difference and summary metrics:

$$
e_d = 10^4 \cdot \left(S^{\text{BBG}}_d - S^{\text{ref}}_d\right), \qquad
\text{MAE}_{\text{pips}} = \frac{1}{|O|} \sum_{d \in O} |e_d|, \qquad
\text{MaxAbs}_{\text{pips}} = \max_{d \in O} |e_d| \tag{A-3}
$$

4. Compute level correlation $r_{\text{lvl}} \gets \text{ComputePearsonCorrelation}(x, y)$ and first-difference correlation $r_\Delta \gets \text{ComputePearsonCorrelation}(\Delta x, \Delta y)$ where $x_m = S^{\text{BBG}}_{d_m}$, $y_m = S^{\text{ref}}_{d_m}$, $\Delta x_m = x_m - x_{m-1}$, $\Delta y_m = y_m - y_{m-1}$.
5. For every gap row $(d_{\text{raw}}, d_{\text{prev}}, d^{\text{true}}, v) \in G[\text{series\_name}]$ with $d^{\text{true}} \in R_{\text{ref}}$ and $\text{start\_date} \le d^{\text{true}} \le \text{end\_date}$, compute $|e^{\text{gap}}| = 10^4 \cdot |v - R_{\text{ref}}[d^{\text{true}}]|$ and track $\text{MaxGap}_{\text{pips}}$.
6. Enforce via `StopUnless`: $\text{MAE}_{\text{pips}} \le \text{max\_mae\_pips}$, $\text{MaxAbs}_{\text{pips}} \le \text{max\_abs\_diff\_pips}$, $\text{MaxGap}_{\text{pips}} \le \text{max\_holiday\_gap\_diff\_pips}$, and $r_\Delta \ge \text{min\_daily\_change\_corr}$.

### Task 4: Construct Aligned Panel (`ConstructAlignedPanel`)

Form the sorted union of aligned dates $D = \text{sorted}\!\left(\bigcup_{s_k \in \mathcal{S}} \text{keys}(A[s_k.\text{name}])\right)$. For each $d \in D$, assemble one row with `Date = d` and each series value $A[s_k.\text{name}].\text{get}(d)$ (`None` if absent). When `spread` is configured, if both $S^{\text{CNH}}_d$ and $S^{\text{CNY}}_d$ are non-missing, compute:

$$
R_d = \frac{S^{\text{CNH}}_d}{S^{\text{CNY}}_d}, \qquad
\Delta_d = S^{\text{CNH}}_d - S^{\text{CNY}}_d, \qquad
\ell_d = \ln\!\left(\frac{S^{\text{CNH}}_d}{S^{\text{CNY}}_d}\right) \tag{A-4}
$$

otherwise set $R_d, \Delta_d, \ell_d$ to `None`. Verify panel dates are strictly increasing and unique via `StopUnless`.

### Task 5: Save Alignment Artifacts (`SaveAlignmentArtifacts`)

Write canonical CSV (`csv_filename`), Excel workbook (`xlsx_filename`, sheets `sheet_name` and `Metadata`), and provenance record `run_record.json` (UTC timestamp, loaded config $\mathcal{C}$, input SHA-256 hashes $H_{\text{in}}$, skipped non-date counts $K_{\text{skip}}$, verification report $V$, and row summary counts) into `cleaned_directory`.

---

## 4. Algorithmic Pseudocode

```{=latex}
\begin{algorithm}[H]
\caption{Bloomberg T173 calendar alignment: orchestration and validation}
\begin{algorithmic}[1]
\Require $\texttt{config\_path}$ (path to YAML config $\mathcal{C}$)
\Ensure Canonical CSV, Excel workbook, and \texttt{run\_record.json} in $\mathcal{C}.\text{cleaned\_directory}$
\Function{ReplicateBloombergT173Alignment}{\texttt{config\_path}}
  \State $\mathcal{C}, H_{\text{in}} \gets$ \Call{ValidateAlignmentConfig}{\texttt{config\_path}}
  \State $A, G, K_{\text{skip}} \gets$ \Call{AlignConfiguredSeries}{$\mathcal{C}$}
  \State $V \gets$ \Call{VerifyAgainstReferenceClock}{$A, G, \mathcal{C}$}
  \State $P \gets$ \Call{ConstructAlignedPanel}{$A, \mathcal{C}$}
  \State \Return \Call{SaveAlignmentArtifacts}{$P, V, K_{\text{skip}}, \mathcal{C}, H_{\text{in}}$}
\EndFunction
\Function{ValidateAlignmentConfig}{\texttt{config\_path}}
  \State load YAML config $\mathcal{C}$ from \texttt{config\_path}
  \State \Call{StopUnless}{required sections, source workbook path, series specs $\mathcal{S}$, and optional spread/verification bounds are valid, ``invalid alignment config''}
  \State compute SHA-256 hashes $H_{\text{in}}$ for $\mathcal{C}.\text{source\_workbook}$ and optional $\mathcal{C}.\text{reference\_clock\_csv}$
  \State \Return $\mathcal{C}, H_{\text{in}}$
\EndFunction
\end{algorithmic}
\end{algorithm}
```

```{=latex}
\begin{algorithm}[H]
\caption{Bloomberg T173 calendar alignment: task wrappers}
\begin{algorithmic}[1]
\Function{AlignConfiguredSeries}{$\mathcal{C}$}
  \State read data rows below $\mathcal{C}.\text{header\_row}$ from $\mathcal{C}.\text{source\_workbook}[\mathcal{C}.\text{sheet\_name}]$
  \State $A \gets$ empty map; $G \gets$ empty map; $K_{\text{skip}} \gets$ empty map
  \For{each $s_k \in \mathcal{C}.\mathcal{S}$}
    \State $R_{\text{raw}} \gets$ empty list; $n_{\text{skip}} \gets 0$
    \For{each row $r$ in data rows}
      \If{$r[s_k.\text{date\_column}]$ is not a valid date}
        \State $n_{\text{skip}} \gets n_{\text{skip}} + 1$; \textbf{continue}
      \EndIf
      \If{$r[s_k.\text{value\_column}]$ is blank}
        \State \textbf{continue}
      \EndIf
      \State parse $v \gets \text{float}(r[s_k.\text{value\_column}])$; \Call{StopUnless}{$v > 0$, ``non-positive quote''}
      \State append $(d_{\text{raw}}, v)$ to $R_{\text{raw}}$
    \EndFor
    \State \Call{StopUnless}{$|R_{\text{raw}}| \ge 1$ and raw dates in $R_{\text{raw}}$ are unique, ``invalid raw series''}
    \State sort $R_{\text{raw}}$ ascending by $d_{\text{raw}}$ as $(d_0, v_0), \dots, (d_{N-1}, v_{N-1})$
    \State $A_k \gets$ empty map; $G_k \gets$ empty list
    \For{$i \gets 0$ \textbf{to} $N - 1$}
      \State $d_i^{\text{true}} \gets$ \Call{PreviousWeekday}{$d_i$} \Comment{(A-1)}
      \State \Call{StopUnless}{$d_i^{\text{true}} \notin A_k$, ``duplicate aligned date''}
      \State $A_k[d_i^{\text{true}}] \gets v_i$
      \If{$i \ge 1$ \textbf{and} \Call{PreviousWeekday}{$d_i$} $\ne d_{i-1}$} \Comment{(A-2)}
        \State append $(d_i, d_{i-1}, d_i^{\text{true}}, v_i)$ to $G_k$
      \EndIf
    \EndFor
    \State $A[s_k.\text{name}] \gets A_k$; $G[s_k.\text{name}] \gets G_k$; $K_{\text{skip}}[s_k.\text{name}] \gets n_{\text{skip}}$
  \EndFor
  \State \Return $A, G, K_{\text{skip}}$
\EndFunction
\Function{VerifyAgainstReferenceClock}{$A, G, \mathcal{C}$}
  \If{$\mathcal{C}.\text{reference\_clock\_csv} = \texttt{None}$}
    \State \Return \texttt{None}
  \EndIf
  \State load positive reference quotes $R_{\text{ref}}$ in $[\mathcal{C}.\text{start\_date}, \mathcal{C}.\text{end\_date}]$ from $\mathcal{C}.\text{reference\_clock\_csv}$
  \State $A_{\text{chk}} \gets A[\mathcal{C}.\text{series\_name}]$; $O \gets \text{sorted}(\text{keys}(A_{\text{chk}}) \cap \text{keys}(R_{\text{ref}}))$
  \State \Call{StopUnless}{$|O| \ge 2$, ``insufficient reference overlap''}
  \State $x \gets [A_{\text{chk}}[d] : d \in O]$; $y \gets [R_{\text{ref}}[d] : d \in O]$; $e \gets [10^4 (x_m - y_m) : m = 0, \dots, |O|-1]$ \Comment{(A-3)}
  \State $\text{MAE}_{\text{pips}} \gets \frac{1}{|O|}\sum_m |e_m|$; $\text{MaxAbs}_{\text{pips}} \gets \max_m |e_m|$
  \State $r_{\text{lvl}} \gets$ \Call{ComputePearsonCorrelation}{$x, y$}
  \State $r_\Delta \gets$ \Call{ComputePearsonCorrelation}{$[x_m - x_{m-1}]_{m=1}^{|O|-1}, [y_m - y_{m-1}]_{m=1}^{|O|-1}$}
  \State $E_{\text{gap}} \gets [10^4 |v - R_{\text{ref}}[d^{\text{true}}]| : (d_{\text{raw}}, d_{\text{prev}}, d^{\text{true}}, v) \in G[\mathcal{C}.\text{series\_name}],\; d^{\text{true}} \in R_{\text{ref}}]$
  \State $\text{MaxGap}_{\text{pips}} \gets \max(E_{\text{gap}})$ if $|E_{\text{gap}}| > 0$ else $0.0$
  \State \Call{StopUnless}{$\text{MAE}_{\text{pips}} \le \mathcal{C}.\text{max\_mae\_pips}$ \textbf{and} $\text{MaxAbs}_{\text{pips}} \le \mathcal{C}.\text{max\_abs\_diff\_pips}$ \textbf{and} $\text{MaxGap}_{\text{pips}} \le \mathcal{C}.\text{max\_holiday\_gap\_diff\_pips}$ \textbf{and} $r_\Delta \ge \mathcal{C}.\text{min\_daily\_change\_corr}$, ``reference-clock verification failed''}
  \State \Return verification summary $V$
\EndFunction
\Function{ConstructAlignedPanel}{$A, \mathcal{C}$}
  \State $D \gets \text{sorted}\!\left(\bigcup_{s_k \in \mathcal{C}.\mathcal{S}} \text{keys}(A[s_k.\text{name}])\right)$; $P \gets$ empty list
  \For{each $d \in D$}
    \State build row $r_d$ with $\texttt{Date} = d$ and $r_d[s_k.\text{name}] \gets A[s_k.\text{name}].\text{get}(d)$ for each $s_k \in \mathcal{C}.\mathcal{S}$
    \If{$\mathcal{C}.\text{spread} \ne \texttt{None}$}
      \State $c_{\text{off}} \gets r_d[\mathcal{C}.\text{offshore\_series}]$; $c_{\text{on}} \gets r_d[\mathcal{C}.\text{onshore\_series}]$
      \If{$c_{\text{off}} \ne \texttt{None}$ \textbf{and} $c_{\text{on}} \ne \texttt{None}$}
        \State $r_d[\texttt{cnh\_per\_cny}] \gets c_{\text{off}} / c_{\text{on}}$; $r_d[\texttt{cnh\_minus\_cny}] \gets c_{\text{off}} - c_{\text{on}}$; $r_d[\texttt{log\_cnh\_over\_cny}] \gets \ln(c_{\text{off}} / c_{\text{on}})$ \Comment{(A-4)}
      \Else
        \State set $\texttt{cnh\_per\_cny}, \texttt{cnh\_minus\_cny}, \texttt{log\_cnh\_over\_cny}$ in $r_d$ to \texttt{None}
      \EndIf
    \EndIf
    \State append $r_d$ to $P$
  \EndFor
  \State \Call{StopUnless}{$|P| \ge 1$ and dates in $P$ are unique and strictly increasing, ``invalid aligned panel''}
  \State \Return $P$
\EndFunction
\Function{SaveAlignmentArtifacts}{$P, V, K_{\text{skip}}, \mathcal{C}, H_{\text{in}}$}
  \State write CSV to $\mathcal{C}.\text{cleaned\_directory} / \mathcal{C}.\text{csv\_filename}$
  \State write Excel workbook (data sheet + \texttt{Metadata} sheet) to $\mathcal{C}.\text{cleaned\_directory} / \mathcal{C}.\text{xlsx\_filename}$
  \State write \texttt{run\_record.json} (timestamp, $\mathcal{C}$, $H_{\text{in}}$, $K_{\text{skip}}$, $V$, summary counts) to $\mathcal{C}.\text{cleaned\_directory}$
  \State \Return $(P, V, \text{run\_record})$
\EndFunction
\end{algorithmic}
\end{algorithm}
```

```{=latex}
\begin{algorithm}[H]
\caption{Bloomberg T173 calendar alignment: shared helpers}
\begin{algorithmic}[1]
\Function{PreviousWeekday}{$d$}
  \State $c \gets d - 1\text{ day}$
  \While{$\text{weekday}(c) \in \{\text{Saturday}, \text{Sunday}\}$}
    \State $c \gets c - 1\text{ day}$
  \EndWhile
  \State \Return $c$
\EndFunction
\Function{ComputePearsonCorrelation}{$x, y$}
  \State $M \gets |x|$; $\bar{x} \gets \frac{1}{M}\sum_{m=0}^{M-1} x_m$; $\bar{y} \gets \frac{1}{M}\sum_{m=0}^{M-1} y_m$
  \State $s_{xx} \gets \sum_{m=0}^{M-1} (x_m - \bar{x})^2$; $s_{yy} \gets \sum_{m=0}^{M-1} (y_m - \bar{y})^2$
  \State \Call{StopUnless}{$s_{xx} > 0$ \textbf{and} $s_{yy} > 0$, ``zero variance in correlation''}
  \State \Return $\left(\sum_{m=0}^{M-1} (x_m - \bar{x})(y_m - \bar{y})\right) / \sqrt{s_{xx} s_{yy}}$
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
| Section 3 (pipeline entry) | Orchestration | `ReplicateBloombergT173Alignment` |
| Section 3, Task 1 | Wrapper | `ValidateAlignmentConfig` |
| Section 3, Task 2 | Wrapper | `AlignConfiguredSeries` |
| Section 3, Task 3 | Wrapper | `VerifyAgainstReferenceClock` |
| Section 3, Task 4 | Wrapper | `ConstructAlignedPanel` |
| Section 3, Task 5 | Wrapper | `SaveAlignmentArtifacts` |
| Section 1 & Section 3, Task 2 | Helper | `PreviousWeekday` |
| Section 3, Task 3 | Helper | `ComputePearsonCorrelation` |
| Section 3, Tasks 1–4 & Helper 2 | Helper | `StopUnless` |

---

## 6. Narrative–Pseudocode Consistency Check and Audit

### 6.1 Eight-Criterion Self-Check

1. **Mapping:** Pass — all 9 functions (1 orchestration, 5 wrappers, 3 helpers) appear in Section 5 with narrative location, layer, and function name.
2. **Notation:** Pass — every symbol in Sections 1–3 ($\mathcal{C}, \mathcal{S}, H_{\text{in}}, A, G, K_{\text{skip}}, V, P, d^{\text{true}}, R_{\text{ref}}, O, e_d, \text{MAE}_{\text{pips}}, \text{MaxAbs}_{\text{pips}}, \text{MaxGap}_{\text{pips}}, r_{\text{lvl}}, r_\Delta, R_d, \Delta_d, \ell_d$) matches the pseudocode one-to-one.
3. **Steps:** Pass — every narrative step appears once in narrative order across wrappers and helpers; repeated logic lives solely in helpers; `ReplicateBloombergT173Alignment` adds no computational step.
4. **Inputs and outputs:** Pass — `Require`, `Ensure`, and `Return` match Sections 2 and 3.
5. **Mathematics:** Pass — equations (A-1)–(A-4) match signs, indices, and operators across narrative and pseudocode.
6. **Subroutines:** Pass — every `\Call{...}{...}` matches the exact function name in Section 5.
7. **Terminology:** Pass — narrative terms (`usdcnh_t173`, `usdcny_t173`, `cnh_per_cny`, `cnh_minus_cny`, `log_cnh_over_cny`, `PreviousWeekday`, `StopUnless`) are used verbatim.
8. **Edge cases:** Pass — `#NAME?` / non-date rows, blank values, non-positive quotes, duplicate dates, optional `reference_clock_csv = None`, optional `spread = None`, missing one leg on a date, and zero-variance correlation are all explicit branches.

### 6.2 Audit Summary

- **Trace:** Pass — every symbol is assigned before read and either consumed downstream or returned; every argument is read in its body.
- **Finite rules:** Pass — every loop iterates over finite configured lists or bounded ranges (`0..N-1`); `PreviousWeekday` executes at most 2 iterations since any weekend spans 2 consecutive days.
- **Checks:** Pass — every `StopUnless` names its symbols, pass rule, and abort action (`CheckFailed`); verification compares independent Bloomberg and Dukascopy data sources.
- **Constants:** Pass — configuration parameters and thresholds are validated once in `ValidateAlignmentConfig` and never reassigned inside loops.
- **Terms & Inputs:** Pass — all terms resolve to Sections 1–3, and every input has an explicit admissible range in Section 2.
- **Unresolved gaps:** None.
