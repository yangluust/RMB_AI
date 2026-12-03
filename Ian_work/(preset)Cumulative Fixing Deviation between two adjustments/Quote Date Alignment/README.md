# Quote date alignment: nine intervals

All 9 intervals have been audited. They affect 18 daily FD dates. Restored daily FD values: **0**. Status: **awaiting original market quotes**.

China published an official fixing on every omitted day. The received table drops a whole pillar row for that day; its preceding night factor spans to the following workbook date. Therefore, the missingness is not solely an incorrect date label.

| Last received predictor | Missing pillar day | Next received day | Affected daily FD dates |
|---|---|---|---:|
| 2017-04-13 | 2017-04-14 | 2017-04-17 | 2 |
| 2017-12-22 | 2017-12-25 | 2017-12-26 | 2 |
| 2018-03-29 | 2018-03-30 | 2018-04-02 | 2 |
| 2018-12-24 | 2018-12-25 | 2018-12-26 | 2 |
| 2019-04-18 | 2019-04-19 | 2019-04-22 | 2 |
| 2019-12-24 | 2019-12-25 | 2019-12-26 | 2 |
| 2020-04-09 | 2020-04-10 | 2020-04-13 | 2 |
| 2020-12-24 | 2020-12-25 | 2020-12-28 | 2 |
| 2021-04-01 | 2021-04-02 | 2021-04-06 | 2 |

## What was checked

- Actual fixings on both affected dates match the original fixing workbook and the existing fixing calendar.
- All nine saved night ratios match their full received endpoints, with the exponent inferred from the corresponding received day ratio.
- Both affected dates in every interval are absent from the current filled daily FD series.
- The PX_CLOSE_1D file matches the received same-date close on only 8 of 1242 compared rows. It is not accepted as the required Tokyo 17:30 quote.
- The user confirmed that the original CFETS and 830/1730 files are not currently available. The bounded source-file search and its exclusions are recorded in output/source_search.json.

## Exact data request

For each missing pillar day, obtain the compatible morning basket index, evening basket index and Tokyo 17:30 USD/CNY market quote. The 27 scalar requirements are listed in [missing_quote_requests.csv](output/missing_quote_requests.csv). Basket-index values need the source weights and rescaling convention, or raw currency quotes that allow those indices to be reconstructed. Official fixing cross rates cannot replace market quotes.

No existing input, model, daily/cumulative FD or regression has been changed. No new FD series or fitted residual is presented as recovered. The whole-interval ratio cannot be divided into two daily ratios without the missing quote endpoints.

The initial R1 training shortage and the separate 2020-12-31 source gap are outside this task. Existing public-holiday transitions that already match the fixing calendar are unaffected.

## Rebuild and validation

Use the existing bundled Python runtime recorded in output/run_metadata.json:

```bash
python code/audit_quote_alignment.py --config config/quote_alignment.json
python code/verify_quote_alignment.py
```

Definitions and restoration conditions are in docs/specification.md. The four audit tables, actual-data codebook, execution identities and numerical checks are in output/. SOURCE_MANIFEST.csv inventories this isolated module. The parent model is not rerun.
