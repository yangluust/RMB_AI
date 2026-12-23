from datetime import date, datetime, timedelta
import math
from pathlib import Path
import tempfile
import unittest

import numpy as np
import openpyxl
import yaml

from cpr_deviation import (
    CheckFailed,
    compute_bloomberg_surprise_comparison,
    compute_within_regime_autocorrelations,
    construct_cpr_deviation,
    load_bloomberg_consensus_workbook,
    replicate_cpr_deviation,
    run_regime_rolling_regression,
    stitch_subperiod_deviations,
    write_workbook,
)
from cpr_deviation.pipeline import RAW_COLUMNS

CODE_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = CODE_ROOT.parent
CONFIG_PATH = CODE_ROOT / "config" / "cpr-deviation.yaml"
LEGACY_CPR_PATH = (
    REPO_ROOT
    / "Xilei_HKAM_Liquidity_Extend_to2024"
    / "1.deviation&regression"
    / "17-24CPR_deviation.xlsx"
)
LEGACY_PILLAR_PATH = (
    REPO_ROOT
    / "Xilei_HKAM_Liquidity_Extend_to2024"
    / "1.deviation&regression"
    / "new_pillar1724.xlsx"
)


def _make_synthetic_rows(*, count, seed=42, shock_index=None, shock_size=0.0):
    rng = np.random.default_rng(seed=seed)
    start = date(2020, 1, 1)
    true_c = 0.0002
    true_b1 = 0.85
    true_b2 = 0.55

    x1 = rng.normal(loc=0.0, scale=0.002, size=count)
    x2 = rng.normal(loc=0.0, scale=0.0015, size=count)
    x3 = rng.normal(loc=0.0, scale=0.001, size=count)

    s_cp = [6.90]
    for n in range(count - 1):
        delta = true_c + true_b1 * x1[n] + true_b2 * x2[n]
        if shock_index is not None and n == shock_index:
            delta += shock_size
        s_cp.append(s_cp[-1] * math.exp(delta))

    rows = []
    for n in range(count):
        cp = s_cp[n]
        close = cp * math.exp(x1[n])
        st_nt = cp * math.exp(x2[n])
        st_dt = cp * math.exp(x3[n])
        s_bar = st_nt * st_dt / cp
        rows.append(
            {
                "Date": start + timedelta(days=n),
                "Xt830": 11.5,
                "Xt1730": 11.5 * math.exp(x3[n]),
                "S_CP": cp,
                "close": close,
                "day_change": st_dt / cp,
                "night_change": st_nt / cp,
                "StDT": st_dt,
                "St+1NT": st_nt,
                "Sbart+1": s_bar,
            }
        )
    return rows


class CprDeviationUnitTests(unittest.TestCase):
    def test_out_of_sample_timing_and_exact_linear_recovery(self):
        window = 10
        shock_idx = 15
        shock_val = 0.005
        raw_rows = _make_synthetic_rows(
            count=25,
            seed=7,
            shock_index=shock_idx,
            shock_size=shock_val,
        )
        regime_spec = (
            {"name": "CL/CP", "source_column": "close"},
            {"name": "NTt+1/CP", "source_column": "St+1NT"},
        )
        result = run_regime_rolling_regression(
            raw_rows=raw_rows,
            regime_spec=regime_spec,
            window_size=window,
            include_intercept=True,
        )

        # Complete rows = 24 (last raw row dropped); retained from index W-1=9..23 => 15 rows.
        self.assertEqual(len(result), 24 - (window - 1))
        self.assertIsNone(result[0]["y_estimate"])
        self.assertIsNone(result[0]["deviation"])
        self.assertIsNotNone(result[0]["Coef_Constant"])
        self.assertIsNotNone(result[-1]["Coef_Constant"])

        # Before shock_idx, out-of-sample forecast is exact.
        for offset in range(1, shock_idx - (window - 1)):
            self.assertAlmostEqual(result[offset]["deviation"], 0.0, places=12)

        # At shock_idx, the lagged window excludes shock_idx, so deviation equals shock_val exactly.
        shock_pos = shock_idx - (window - 1)
        self.assertAlmostEqual(result[shock_pos]["deviation"], shock_val, places=12)

    def test_warmup_masking_and_realization_date_shift_identity(self):
        window = 8
        raw_rows = _make_synthetic_rows(count=45, seed=11, shock_index=25, shock_size=-0.003)
        regime_2 = (
            {"name": "CL/CP", "source_column": "close"},
            {"name": "NTt+1/CP", "source_column": "St+1NT"},
        )
        regime_3 = (
            {"name": "CL/CP", "source_column": "close"},
            {"name": "NTt+1/CP", "source_column": "St+1NT"},
            {"name": "DT/CP", "source_column": "StDT"},
        )
        tables = {
            "regime_2": run_regime_rolling_regression(
                raw_rows=raw_rows,
                regime_spec=regime_2,
                window_size=window,
                include_intercept=True,
            ),
            "regime_3": run_regime_rolling_regression(
                raw_rows=raw_rows,
                regime_spec=regime_3,
                window_size=window,
                include_intercept=True,
            ),
        }
        dates = [row["Date"] for row in tables["regime_2"]]
        subperiods = (
            {"start_date": dates[0], "end_date": dates[14], "regime": "regime_2"},
            {"start_date": dates[15], "end_date": dates[-1], "regime": "regime_3"},
        )
        combined = stitch_subperiod_deviations(
            regime_tables=tables,
            subperiods=subperiods,
            window_size=window,
        )

        # First W rows of segment 1 and segment 2 are masked to None.
        for j in range(window):
            self.assertIsNone(combined[j]["deviation"])
            self.assertIsNone(combined[15 + j]["deviation"])
        self.assertIsNotNone(combined[window]["deviation"])
        self.assertIsNotNone(combined[15 + window]["deviation"])

        cpr_rows = construct_cpr_deviation(
            combined_rows=combined,
            identity_tolerance=1e-12,
        )
        self.assertEqual(len(cpr_rows), len(combined))
        self.assertIsNone(cpr_rows[0]["CPR_deviation"])
        for k in range(1, len(cpr_rows)):
            prev_dev = combined[k - 1]["deviation"]
            if prev_dev is None:
                self.assertIsNone(cpr_rows[k]["CPR_deviation"])
                self.assertIsNone(cpr_rows[k]["CPR_estimate"])
            else:
                self.assertAlmostEqual(cpr_rows[k]["CPR_deviation"], prev_dev, places=12)

    def test_overlapping_subperiods_fail_clearly(self):
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            raw_rows = _make_synthetic_rows(count=40, seed=3)
            raw_path = tmp / "input.xlsx"
            write_workbook(rows=raw_rows, columns=RAW_COLUMNS, path=raw_path)

            bad_cfg = {
                "paths": {
                    "input_workbook": str(raw_path),
                    "cleaned_directory": str(tmp / "cleaned"),
                    "output_directory": str(tmp / "output"),
                },
                "estimation": {
                    "window_size": 10,
                    "include_intercept": True,
                    "identity_tolerance": 1e-12,
                },
                "regimes": {
                    "regime_2": [
                        {"name": "CL/CP", "source_column": "close"},
                        {"name": "NTt+1/CP", "source_column": "St+1NT"},
                    ]
                },
                "subperiods": [
                    {"start_date": "2020-01-10", "end_date": "2020-01-25", "regime": "regime_2"},
                    {"start_date": "2020-01-20", "end_date": "2020-02-05", "regime": "regime_2"},
                ],
            }
            cfg_path = tmp / "bad.yaml"
            with cfg_path.open("w", encoding="utf-8") as handle:
                yaml.safe_dump(bad_cfg, handle)

            with self.assertRaises(CheckFailed):
                replicate_cpr_deviation(config_path=cfg_path)

    def test_within_regime_autocorrelations_exact_and_no_cross_boundary_pairs(self):
        start = date(2020, 1, 1)
        # 3 segments of length 10 each: seg 1 (regime_2), seg 2 (regime_3), seg 3 (regime_2).
        # With W=3 warm-up mask on predictor dates, realization-date CPR_deviation[k] = dev[k-1]:
        #   seg 1 predictors: indices 0..9 -> dev[0..2]=None, dev[3..9] non-None (7 obs)
        #     => CPR_deviation[4..10] belong to seg 1 (notice index 10 is seg 2's start_date!)
        #   seg 2 predictors: indices 10..19 -> dev[10..12]=None, dev[13..19] non-None (7 obs)
        #     => CPR_deviation[14..20] belong to seg 2 (index 20 is seg 3's start_date!)
        #   seg 3 predictors: indices 20..29 -> dev[20..22]=None, dev[23..28] non-None (6 obs; dev[29] shifts past end)
        #     => CPR_deviation[24..29] belong to seg 3.
        total_rows = 30
        dates = [start + timedelta(days=i) for i in range(total_rows)]
        subperiods = (
            {"start_date": dates[0], "end_date": dates[9], "regime": "regime_2"},
            {"start_date": dates[10], "end_date": dates[19], "regime": "regime_3"},
            {"start_date": dates[20], "end_date": dates[29], "regime": "regime_2"},
        )

        # Deterministic sequences with exact known autocorrelations:
        # seg 1 (7 obs): alternating +1, -1, +1, -1, +1, -1, +1 => lag-1 = -1.0, lag-2 = +1.0
        seg1_vals = [1.0, -1.0, 1.0, -1.0, 1.0, -1.0, 1.0]
        # seg 2 (7 obs): linear ramp 1..7 => lag-1 = +1.0, lag-2 = +1.0
        seg2_vals = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0]
        # seg 3 (6 obs): alternating +1, -1, +1, -1, +1, -1 => lag-1 = -1.0, lag-2 = +1.0
        seg3_vals = [1.0, -1.0, 1.0, -1.0, 1.0, -1.0]

        cpr_vals = [None] * total_rows
        for offset, val in enumerate(seg1_vals):
            cpr_vals[4 + offset] = val
        for offset, val in enumerate(seg2_vals):
            cpr_vals[14 + offset] = val
        for offset, val in enumerate(seg3_vals):
            cpr_vals[24 + offset] = val

        cpr_rows = [
            {"Date": dates[k], "close": 7.0, "CPR_estimate": 7.0, "CPR_deviation": cpr_vals[k]}
            for k in range(total_rows)
        ]
        # Distinct Adj_R2 per segment to verify training-window alignment (row k - 2):
        #   seg 1 (indices 0..9): 0.90, seg 2 (10..19): 0.80, seg 3 (20..29): 0.95
        combined_rows = [
            {
                "Date": dates[k],
                "Adj_R2": 0.90 if k < 10 else (0.80 if k < 20 else 0.95),
            }
            for k in range(total_rows)
        ]
        regimes = {
            "regime_2": ({"name": "CL/CP", "source_column": "close"}, {"name": "NTt+1/CP", "source_column": "St+1NT"}),
            "regime_3": (
                {"name": "CL/CP", "source_column": "close"},
                {"name": "NTt+1/CP", "source_column": "St+1NT"},
                {"name": "DT/CP", "source_column": "StDT"},
            ),
        }

        result = compute_within_regime_autocorrelations(
            cpr_rows=cpr_rows,
            combined_rows=combined_rows,
            subperiods=subperiods,
            regimes=regimes,
            window_size=30,
            include_intercept=True,
            lags=[1, 2],
        )

        sub_res = result["by_subperiod"]
        self.assertEqual([item["n_obs"] for item in sub_res], [7, 7, 6])
        self.assertAlmostEqual(sub_res[0]["mean_adj_r2"], 0.90, places=12)
        self.assertAlmostEqual(sub_res[1]["mean_adj_r2"], 0.80, places=12)
        self.assertAlmostEqual(sub_res[2]["mean_adj_r2"], 0.95, places=12)
        self.assertAlmostEqual(sub_res[0]["mean_r2"], 1.0 - 0.10 * 27 / 29, places=12)
        self.assertAlmostEqual(sub_res[1]["mean_r2"], 1.0 - 0.20 * 26 / 29, places=12)
        # Verify seg 1 captures its shifted final realization on dates[10] (seg 2's start_date).
        self.assertEqual(sub_res[0]["last_realization_date"], dates[10].isoformat())
        # Verify seg 2 starts cleanly at dates[14], excluding the orphan boundary observation at dates[10].
        self.assertEqual(sub_res[1]["first_realization_date"], dates[14].isoformat())

        self.assertEqual(sub_res[0]["lags"]["1"]["n_pairs"], 6)
        self.assertAlmostEqual(sub_res[0]["lags"]["1"]["autocorrelation"], -1.0, places=12)
        self.assertEqual(sub_res[0]["lags"]["2"]["n_pairs"], 5)
        self.assertAlmostEqual(sub_res[0]["lags"]["2"]["autocorrelation"], 1.0, places=12)

        self.assertEqual(sub_res[1]["lags"]["1"]["n_pairs"], 6)
        self.assertAlmostEqual(sub_res[1]["lags"]["1"]["autocorrelation"], 1.0, places=12)
        self.assertEqual(sub_res[1]["lags"]["2"]["n_pairs"], 5)
        self.assertAlmostEqual(sub_res[1]["lags"]["2"]["autocorrelation"], 1.0, places=12)

        self.assertEqual(sub_res[2]["lags"]["1"]["n_pairs"], 5)
        self.assertAlmostEqual(sub_res[2]["lags"]["1"]["autocorrelation"], -1.0, places=12)

        # Pooled regime_2 combines strictly within-segment pairs from seg 1 (6) and seg 3 (5) = 11 pairs.
        reg2 = result["by_regime"]["regime_2"]
        self.assertEqual(reg2["segments"], [1, 3])
        self.assertEqual(reg2["n_obs"], 13)
        self.assertAlmostEqual(reg2["mean_adj_r2"], (7 * 0.90 + 6 * 0.95) / 13.0, places=12)
        self.assertEqual(reg2["lags"]["1"]["n_pairs"], 11)
        self.assertAlmostEqual(reg2["lags"]["1"]["autocorrelation"], -1.0, places=12)
        self.assertEqual(reg2["lags"]["2"]["n_pairs"], 9)
        self.assertAlmostEqual(reg2["lags"]["2"]["autocorrelation"], 1.0, places=12)

        # Pooled regime_3 uses only seg 2.
        reg3 = result["by_regime"]["regime_3"]
        self.assertEqual(reg3["segments"], [2])
        self.assertEqual(reg3["lags"]["1"]["n_pairs"], 6)
        self.assertAlmostEqual(reg3["lags"]["1"]["autocorrelation"], 1.0, places=12)

        # Invalid lag specifications fail clearly.
        for bad_lags in ([], [0], [1, 1], [True]):
            with self.assertRaises(CheckFailed):
                compute_within_regime_autocorrelations(
                    cpr_rows=cpr_rows,
                    combined_rows=combined_rows,
                    subperiods=subperiods,
                    regimes=regimes,
                    window_size=30,
                    include_intercept=True,
                    lags=bad_lags,
                )

    def test_bloomberg_workbook_loader_and_surprise_comparison(self):
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "bloomberg consensus"
            ws.append(["Date", "Bloomberg consensus", "Date", "CPR"])
            ws.append(["#NAME?", 6.95, "#NAME?", 6.90])

            start = date(2020, 1, 1)
            dates = [start + timedelta(days=i) for i in range(12)]
            # Segment 1 (regime_2): indices 0..5 -> realizations at k=1..6 (6 obs)
            # Segment 2 (regime_3): indices 6..11 -> realizations at k=7..11 (5 obs)
            s_cp_vals = [7.0 + 0.01 * i for i in range(12)]
            # Alternating +/- log surprise in seg 1, linear positive ramp in seg 2
            log_surp = [
                0.0,
                0.001, -0.001, 0.001, -0.001, 0.001, -0.001,
                0.001, 0.002, 0.003, 0.004, 0.005,
            ]
            for i in range(12):
                fc_i = s_cp_vals[i] * math.exp(-log_surp[i])
                ws.append([datetime(dates[i].year, dates[i].month, dates[i].day), fc_i, datetime(dates[i].year, dates[i].month, dates[i].day), s_cp_vals[i]])
            bbg_path = tmp / "bbg.xlsx"
            wb.save(filename=bbg_path)

            loaded = load_bloomberg_consensus_workbook(path=bbg_path, sheet_name="bloomberg consensus")
            self.assertEqual(len(loaded["skipped_anchor_rows"]), 2)
            self.assertEqual(len(loaded["forecast_by_date"]), 12)
            self.assertEqual(len(loaded["cpr_by_date"]), 12)

            # Build matching cpr_rows / combined_rows where CPR_deviation == log_surp on seg 1 and == -log_surp on seg 2
            subperiods = (
                {"start_date": dates[0], "end_date": dates[5], "regime": "regime_2"},
                {"start_date": dates[6], "end_date": dates[11], "regime": "regime_3"},
            )
            cpr_rows = []
            combined_rows = []
            for k in range(12):
                combined_rows.append({"Date": dates[k], "S_CP": s_cp_vals[k]})
                if k == 0:
                    cpr_rows.append({"Date": dates[k], "close": s_cp_vals[k], "CPR_estimate": None, "CPR_deviation": None})
                else:
                    dev_k = log_surp[k] if k <= 6 else -log_surp[k]
                    est_k = s_cp_vals[k] * math.exp(-dev_k)
                    cpr_rows.append({"Date": dates[k], "close": s_cp_vals[k], "CPR_estimate": est_k, "CPR_deviation": dev_k})

            result = compute_bloomberg_surprise_comparison(
                cpr_rows=cpr_rows,
                combined_rows=combined_rows,
                subperiods=subperiods,
                bloomberg_data=loaded,
                lags=[1, 2],
                cpr_identity_tolerance=1e-9,
                sensitivity_exclude_segment=2,
            )

            self.assertEqual(result["data_audit"]["overlap_count"], 11)
            self.assertAlmostEqual(result["data_audit"]["max_abs_diff_cnymusd_vs_s_cp"], 0.0, places=12)
            self.assertAlmostEqual(result["by_regime"]["regime_2"]["log"]["pearson_r"], 1.0, places=12)
            self.assertAlmostEqual(result["by_regime"]["regime_2"]["log"]["sign_agreement"], 1.0, places=12)
            self.assertAlmostEqual(result["by_regime"]["regime_3"]["log"]["pearson_r"], -1.0, places=12)
            self.assertAlmostEqual(result["by_regime"]["regime_3"]["log"]["sign_agreement"], 0.0, places=12)
            self.assertAlmostEqual(
                result["sensitivity"]["overall_excluding_segment"]["log"]["pearson_r"],
                1.0,
                places=12,
            )
            self.assertAlmostEqual(
                result["autocorrelation"]["bloomberg_surprise_log"]["by_regime"]["regime_2"]["1"]["autocorrelation"],
                -1.0,
                places=12,
            )
            self.assertAlmostEqual(
                result["autocorrelation"]["bloomberg_surprise_log"]["by_regime"]["regime_3"]["1"]["autocorrelation"],
                1.0,
                places=12,
            )

            # CNYMUSD != S_CP fails clearly
            bad_combined = [dict(row) for row in combined_rows]
            bad_combined[3]["S_CP"] += 0.01
            with self.assertRaises(CheckFailed):
                compute_bloomberg_surprise_comparison(
                    cpr_rows=cpr_rows,
                    combined_rows=bad_combined,
                    subperiods=subperiods,
                    bloomberg_data=loaded,
                    lags=[1],
                    cpr_identity_tolerance=1e-9,
                )

            # Unexpected #NAME? after row 2 fails clearly
            ws.append(["#NAME?", 7.10, datetime(2020, 1, 13), 7.11])
            bad_path = tmp / "bad_bbg.xlsx"
            wb.save(filename=bad_path)
            with self.assertRaises(CheckFailed):
                load_bloomberg_consensus_workbook(path=bad_path, sheet_name="bloomberg consensus")


class CprDeviationReplicationTests(unittest.TestCase):
    @staticmethod
    def _load_legacy_cpr_by_date():
        wb = openpyxl.load_workbook(filename=LEGACY_CPR_PATH, read_only=True, data_only=True)
        try:
            legacy_rows = list(wb.active.iter_rows(values_only=True))[1:]
        finally:
            wb.close()

        legacy_by_date = {}
        for row in legacy_rows:
            d = row[0].date() if isinstance(row[0], datetime) else row[0]
            legacy_by_date.setdefault(d, []).append(
                {
                    "close": row[1],
                    "CPR_estimate": row[2],
                    "CPR_deviation": row[3],
                }
            )
        return legacy_by_date

    def test_configured_pipeline_with_rebuilt_pillars_retains_2020_12_31(self):
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            result = replicate_cpr_deviation(
                config_path=CONFIG_PATH,
                base_directory=CODE_ROOT,
                cleaned_directory_override=tmp / "cleaned",
                output_directory_override=tmp / "output",
            )
            self.assertTrue((tmp / "cleaned" / "regime_2_rolling_deviation.xlsx").exists())
            self.assertTrue((tmp / "cleaned" / "regime_3_rolling_deviation.xlsx").exists())
            self.assertTrue((tmp / "cleaned" / "combined_df.xlsx").exists())
            self.assertTrue((tmp / "output" / "cpr_deviation.xlsx").exists())
            self.assertTrue((tmp / "output" / "run_record.json").exists())

        cpr_rows = result["cpr_rows"]
        self.assertEqual(len(cpr_rows), 1532)
        dates = [row["Date"] for row in cpr_rows]
        self.assertEqual(dates[0], date(2017, 2, 20))
        self.assertEqual(dates[-1], date(2023, 6, 28))
        self.assertEqual(len(dates), len(set(dates)))
        self.assertIn(date(2020, 12, 31), dates)
        self.assertIn(date(2022, 4, 18), dates)

        legacy_by_date = self._load_legacy_cpr_by_date()
        repaired_overlap = {
            date(2022, 3, 21),
            date(2022, 3, 22),
            date(2022, 3, 23),
            date(2022, 3, 24),
            date(2022, 3, 25),
        }
        split_idx = dates.index(date(2020, 12, 31))
        # Restoring 2020-12-31 updates 2020-12-31 plus the next 31 realization dates (30 rolling windows + 1 shift).
        split_window_dates = set(dates[split_idx : split_idx + 32])

        # Restoring 2022-04-18 in Segment 7 updates 2022-04-14..2022-04-18 and the rolling windows spanning them.
        easter_start_idx = dates.index(date(2022, 4, 14))
        seg7_dates = [d for d in dates if date(2022, 3, 18) <= d <= date(2022, 9, 1)]
        # Segment 7 warm-up ends 1 day earlier (2022-05-10) and rolling windows using 2022-04-14/2022-04-18 extend 31 rows after 2022-04-18.
        easter_2022_window_dates = set(dates[easter_start_idx : dates.index(date(2022, 4, 18)) + 32]) & set(seg7_dates)

        # On 2020-12-31, CPR_deviation equals 2020-12-30's residual (which legacy shifted onto 2021-01-04).
        self.assertAlmostEqual(
            cpr_rows[split_idx]["CPR_deviation"],
            legacy_by_date[date(2021, 1, 4)][0]["CPR_deviation"],
            places=12,
        )

        compared = 0
        for row in cpr_rows:
            d = row["Date"]
            if d in repaired_overlap:
                self.assertIsNone(row["CPR_deviation"])
                self.assertIsNone(row["CPR_estimate"])
                continue
            if d in split_window_dates:
                self.assertIsNotNone(row["CPR_deviation"])
                continue
            if d in easter_2022_window_dates:
                continue

            legacy_entry = legacy_by_date[d][0]
            self.assertAlmostEqual(row["close"], legacy_entry["close"], places=12)
            if legacy_entry["CPR_deviation"] is None:
                self.assertIsNone(row["CPR_deviation"])
                self.assertIsNone(row["CPR_estimate"])
            else:
                self.assertIsNotNone(row["CPR_deviation"])
                self.assertAlmostEqual(row["CPR_deviation"], legacy_entry["CPR_deviation"], places=12)
                self.assertAlmostEqual(row["CPR_estimate"], legacy_entry["CPR_estimate"], places=11)
            compared += 1

        self.assertEqual(compared, 1532 - 5 - 32 - len(easter_2022_window_dates))

    def test_matches_legacy_workbook_with_legacy_pillar_input(self):
        with CONFIG_PATH.open("r", encoding="utf-8") as handle:
            legacy_cfg = yaml.safe_load(handle)
        legacy_cfg["paths"]["input_workbook"] = str(LEGACY_PILLAR_PATH)

        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            tmp_cfg = tmp / "legacy_cpr.yaml"
            with tmp_cfg.open("w", encoding="utf-8") as handle:
                yaml.safe_dump(legacy_cfg, handle)
            result = replicate_cpr_deviation(
                config_path=tmp_cfg,
                base_directory=CODE_ROOT,
                cleaned_directory_override=tmp / "cleaned",
                output_directory_override=tmp / "output",
            )

        cpr_rows = result["cpr_rows"]
        self.assertEqual(len(cpr_rows), 1530)
        legacy_by_date = self._load_legacy_cpr_by_date()
        repaired_overlap = {
            date(2022, 3, 21),
            date(2022, 3, 22),
            date(2022, 3, 23),
            date(2022, 3, 24),
            date(2022, 3, 25),
        }
        compared = 0
        for row in cpr_rows:
            d = row["Date"]
            if d in repaired_overlap:
                self.assertIsNone(row["CPR_deviation"])
                self.assertIsNone(row["CPR_estimate"])
                continue
            legacy_entry = legacy_by_date[d][0]
            self.assertAlmostEqual(row["close"], legacy_entry["close"], places=12)
            if legacy_entry["CPR_deviation"] is None:
                self.assertIsNone(row["CPR_deviation"])
                self.assertIsNone(row["CPR_estimate"])
            else:
                self.assertIsNotNone(row["CPR_deviation"])
                self.assertAlmostEqual(row["CPR_deviation"], legacy_entry["CPR_deviation"], places=12)
                self.assertAlmostEqual(row["CPR_estimate"], legacy_entry["CPR_estimate"], places=11)
            compared += 1

        self.assertEqual(compared, 1525)


if __name__ == "__main__":
    unittest.main()
