# Baseline Regression M2 L-spline C-kink (Extensive + Pooled C)

Same extensive-margin L-spline / C-kink menu as
`Baseline Regression M2 L-spline C-kink (Extensive)`, with two substitutions
taken from `Baseline Regression cleaned M2 (pooled c)` at \(c=0.4221\):

1. revision direction is the sign of the cleaned revision;
2. the lagged forecast control is the cleaned prior log.

The fixing-deviation noise band is unchanged. A raw up that becomes a cleaned
down is coded \(D^{d,clean}=1\) and remains in the full-sample linear probability model.

## Run

From the project root:

```bash
/usr/local/bin/python3.13 "Baseline Regression M2 L-spline C-kink (Extensive+Pooled C)/code/run_all.py"
```

S0 is a validation gate against `E_clean_dir_Du_clean`, `E_clean_dir_Dd_clean`,
and `E_clean_dir_Dminus_clean`. Later stages do not run if that gate fails.

Definitions and the regression menu are in `REGRESSION_SPECIFICATION.md`.
Numeric findings are written to `RESULTS.md` by `code/write_results.py`.
