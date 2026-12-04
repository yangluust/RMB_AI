# Handoff: early-quarter state is missing

Date: 2026-12-02.

In `Baseline Regression M2 intensive state`, a day with fewer than 10 prior returns in the quarter is not labelled high or low. `rt_state2` and `state_high` are missing. Those rows stay in the replication sample (4,398) and are dropped from the whole state ladder, so I0, I1, I2, the direction split, and absolute-by-sign share one sample: 3,630 revisions, 640 dates. 768 revisions on 122 dates are dropped. The previous quarter's label is not used.

The two reasons recorded in section 3 of `intensive_state_logic_flow.md`: do not use later days of the quarter to label its start, and leave the first days of the quarter for institutions to judge the current state. After 10 already-realised days, quarter-to-date vol through t−1 is compared with 27.63bp.

`code/build_state_sample.py` overrides the lag fill in `state_daily.csv`. That file and the state-comparison module are unchanged. `code/run_models.py` estimates the ladder only on rows with an observed state. Replication still matches Signed Revision `main` at max|diff| = 0 before the ladder is written.

The five-state robustness file was not re-estimated. It still uses the previous-quarter fill. On that filled sample the signed state coefficient is −18.75 under Lbin (t −1.20) and −18.81 under the spline (t −1.19); both are insignificant. `RESULTS.md` says so.

Current ladder, date-clustered CR1: signed I1 state −43.61 (t −2.52); absolute I1 state +55.23 (t 3.24). Signed I2 interactions are +61.69 (t 1.14) and −14.62 (t −0.77). On negative revisions the I1 state is +60.96 (t 3.50); on positive revisions it is +16.33 (t 0.57).
