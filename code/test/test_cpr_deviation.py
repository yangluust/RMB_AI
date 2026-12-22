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
    construct_cpr_deviation,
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
        self.assertEqual(len(cpr_rows), 1531)
        dates = [row["Date"] for row in cpr_rows]
        self.assertEqual(dates[0], date(2017, 2, 20))
        self.assertEqual(dates[-1], date(2023, 6, 28))
        self.assertEqual(len(dates), len(set(dates)))
        self.assertIn(date(2020, 12, 31), dates)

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

        self.assertEqual(compared, 1531 - 5 - 32)

    def test_matches_legacy_workbook_with_legacy_pillar_input(self):
        with CONFIG_PATH.open("r", encoding="utf-8") as handle:
            legacy_cfg = yaml.safe_load(handle)
        legacy_cfg["paths"]["input_workbook"] = str(REPO_ROOT / "rawdata" / "new_pillar1724.xlsx")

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
