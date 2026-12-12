# Baseline Regression cleaned M2 (pooled c)

M2 extensive and intensive models using a **constant cleaned forecast** with
\(c=0.4221\) (the pooled consensus weight). This module is additive: it does
not overwrite the raw M2 extensive/intensive results.

## What is cleaned

For each report state,

\[
b=\frac{f-cF}{1-c},\qquad c=0.4221,
\]

where \(f\) is the raw report level and \(F\) is the prior same-target
consensus. The cleaned revision is

\[
Y^{clean}_{it}=10000\left(\log b_{it}-\log b_{i,t-1}\right).
\]

The cleaned **prior control** is \(\log b_{i,t-1}\), the held cleaned level on
the previous fixing day. Inaction is held, so D=0 rows have exactly zero
cleaned revision; only report states are converted.

## Samples

| Item | N |
|---|---:|
| M2 base rows | 232,178 |
| M2 D=1 revisions | 4,398 |
| base rows with cleaned prior | 231,446 |
| D=1 with cleaned revision | 4,386 |
| D=1 cleaned zero | 0 |
| D=1 direction changed | 260 |
| raw up / down, full D=1 | 1,681 / 2,717 |
| raw up / down, cleaned D=1 sample | 1,676 / 2,710 |
| cleaned up / down | 1,746 / 2,640 |

Raw revision reconciliation against the report-state table: max absolute
difference \(2.3\times10^{-13}\) bp over 4,387 matched revisions. D=0 rows
have zero artificial cleaned revisions.

## Headline

- **Intensive raw signed** replicates the old result: \(Z^+=-49.08\)
  (\(t=-2.02\)), \(Z^-=18.88\) (\(t=2.20\)), N=4,398.
- **Intensive cleaned signed**: \(Z^+=-72.32\) (\(t=-1.71\)),
  \(Z^-=-9.90\) (\(t=-0.63\)), N=4,386. The \(Z^-\) association flips sign and
  loses significance; rescaled by \(1-c=0.5779\), \(Z^+\approx-41.8\),
  \(Z^-\approx-5.7\).
- **Intensive cleaned absolute, cleaned directions**: up group
  \(Z^+=-67.87\) (\(t=-1.24\)), N=1,746; down group \(Z^+=49.60\)
  (\(t=1.27\)), N=2,640. Neither is significant at 5%.
- **Extensive** with controls is not significant; the cleaned prior and
  cleaned-direction models are in `output/results.json`.

## Structure

```text
Baseline Regression cleaned M2 (pooled c)/
  README.md
  AGENTS.md
  REGRESSION_SPECIFICATION.md
  config/cleaned_m2.json
  input/report_availability.csv.gz
  input/daily_availability.csv.gz
  code/build_cleaned_parent.py
  code/run_models.py
  output/cleaned_m2_parent.csv.gz
  output/coverage.json
  output/codebook.json
  output/results.json
  output/coefficients.csv
  output/summary.csv
  output/RESULTS.md
```

## Run

From this folder:

```sh
/usr/local/bin/python3.13 code/build_cleaned_parent.py
/usr/local/bin/python3.13 code/run_models.py
```

The two input tables are frozen copies from the legacy rolling-c conversion:

- `input/report_availability.csv.gz` — 9,285 report states, raw level,
  reference consensus, previous report id.
- `input/daily_availability.csv.gz` — 307,758 daily rows mapping each
  institution-target-fixing-day to the held report state.

They are copied, not rebuilt; SHA-256 is recorded in `output/coverage.json`.

## Caveats

- \(c\) is fixed at 0.4221; no first-stage uncertainty is propagated.
- The same-day report-timing problem is not resolved by cleaning.
- Cleaning mechanically rescales the outcome by \(1/(1-c)=1.73\); compare
  rescaled or standardized effects, not raw cleaned coefficients.
- These are conditional associations, not causal effects, and not a structural
  private-belief estimate.
