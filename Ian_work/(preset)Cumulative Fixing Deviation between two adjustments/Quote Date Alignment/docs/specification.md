# FD quote date alignment: source evidence and restoration contract

## Question and scope

Audit the nine received-pillar rows for which the next workbook date differs from the next date in the existing fixing calendar. The scope is fixing dates 2017-01-04 through 2022-02-28. This task concerns the eighteen associated daily FD gaps. The initial R1 training shortage and the 2020-12-31 missing pillar are separate issues and are not changed here.

Fixing Deviation (FD) is the existing model's log residual, multiplied by 10,000 for basis-point output. The current filled series uses ex-post in-sample training-period residuals and later rolling residuals. This audit does not estimate a new FD model.

## Sources and evidence hierarchy

- `input/received/cpr_memo/new_pillar1724.xlsx` is a received processed table, not an upstream intraday quote fact table. Its Date, Xt830, Xt1730, S_CP, close, day_change, night_change, StDT, St+1NT and Sbart+1 are retained byte-for-byte.
- `input/original/bloomberg/cpr_2016_2023.xlsx` supplies official fixing observations. Its USD/CNY field is RMB per USD. Its other currency columns are official fixing rates, not market quotes at the required clocks.
- The preset's immutable input panel supplies the existing canonical fixing calendar. Each date must have one nonmissing central parity; the selected dates are independently compared with the original fixing workbook.
- `input/original/bloomberg/close_rate_2010_2023.xlsx` has a PX_CLOSE_1D field. A value at the same date is only a candidate; this file does not establish equivalence to the memo's Tokyo 17:30 market quote.
- Memo sections 3.2, 4.1, 4.3 and 4.4 (pages 3-5) distinguish corrected quotation labels, Chinese non-fixing holidays and interval-based night pillars. Meeting passages 35:35-38:03 and 40:57-43:46 require full interval coverage in pillar construction. The meeting does not authorize replacing missing market quotes with official fixing rates.

## Definitions and independent checks

For each mismatch define the start as the existing predictor/workbook date, the intervening date as the next canonical fixing date, and the end as the next workbook date. There is exactly one intervening fixing day in each selected interval. Its complete pillar row is absent. Both the intervening and end dates have an observed Chinese fixing in the original source.

The received basket indices are X_morning and X_evening. Their clocks are 08:30 and 17:30 in Asia/Tokyo, corresponding to 07:30 and 16:30 in Asia/Shanghai. This clock contract is taken from the memo, not inferred from a date label.

For descriptive verification only, infer the received row's exponent k from `log(day_change) / log(X_evening / X_morning)`. This observed exponent is not a new or independently verified CFETS weight. The interval identity is:

`night_change = (X_morning_at_end / X_evening_at_start) ** k`.

Also check `St+1NT = S_CP_at_start * night_change`. These checks establish that the saved component spans start-evening to end-morning, rather than ending on the intervening morning. They do not establish the values at the intervening clocks or independently verify the upstream basket construction.

Recovering two daily residuals requires splitting this interval. The first night ratio needs the intervening morning basket index. The second needs the intervening evening basket index, the end-morning index already present, the intervening actual fixing, and the intervening market close under the received quotation contract. In R3, the intervening day ratio is also required. A whole-interval ratio does not determine both missing basket indices.

## Analysis tables and keys

- interval_audit: one mismatched interval; key case_id, unique start_predictor_date.
- affected_fixing_dates: one affected daily fixing; key fixing_date; foreign key case_id to interval_audit. Distinguish missing_intermediate_pillar from missing_preceding_predictor_row.
- received_endpoint_rows: one retained endpoint row; key case_id plus endpoint_role; foreign key case_id. These are source extracts in the analysis-output layer.
- missing_quote_requests: one required scalar quote/index; key quote_request_id; unique case_id plus source_column. For each intervening date request Xt830, Xt1730 and close. Values are intentionally missing. Basket indices require the source's exact weights and annual rescaling, or raw currency quotes and sufficient metadata to reproduce them.
- actual_data_codebook: one field per table, with definition, unit, actual row/missing/unique counts and applicable numeric extrema. These audit and request tables are generated analysis artifacts, not a new normalized source-data layer.

## Repair boundary

No eighteen-date repair is identified by the available files. The user confirmed the missing upstream quote files are not currently available. Preserve the existing daily and cumulative FD series and regressions. Do not fit multi-day intervals with the single-day estimator and assign the resulting residual to individual dates. Do not carry quotes forward or interpolate them to make a visually continuous curve.

When compatible quotes become available, stage them as immutable inputs with provenance and timestamps, validate quotation clocks/units/basket scaling, reconstruct the two daily transitions, and use the existing segment-specific 30-observation estimator in an isolated output variant. Adding valid observations will change subsequent training windows, so future numerical recovery must re-estimate the appropriate variant, not splice a few residual values into the saved series. Adoption into primary analysis and downstream refits are separate actions.

## Execution and reporting

Read protected inputs, check their identities, generate audit tables and quote requests, independently verify all nine endpoint identities and eighteen daily gaps, then generate README.md from output/results.json. Runtime, effective configuration, code/input/output identities and validation are saved under output/. The source-file search excludes the legacy project and checks Desktop/Downloads for the missing CFETS/830/1730/pillar file names. User confirmation is recorded as source availability evidence.

This module uses the existing bundled runtime without installing dependencies. Its actual package versions are recorded; no resolved environment lock or Git checkout is claimed. The before-state protection record must never be regenerated to disguise changed scientific assets.
