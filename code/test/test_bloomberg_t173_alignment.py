from datetime import date, datetime
import math
from pathlib import Path
import tempfile
import unittest

import openpyxl
import yaml

from bloomberg_t173_alignment import (
    CheckFailed,
    align_configured_series,
    compute_pearson_correlation,
    construct_aligned_panel,
    previous_weekday,
    replicate_bloomberg_t173_alignment,
)

CODE_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = CODE_ROOT.parent
CONFIG_PATH = CODE_ROOT / "config" / "bloomberg-t173-alignment.yaml"
LEGACY_CLOSE_PATH = REPO_ROOT / "rawdata" / "pillar_construction" / "close rate (new).xlsx"


class BloombergT173AlignmentUnitTests(unittest.TestCase):
    def test_previous_weekday_maps_weekdays_and_leap_day(self):
        self.assertEqual(previous_weekday(trade_date=date(2024, 4, 1)), date(2024, 3, 29))  # Mon -> Fri
        self.assertEqual(previous_weekday(trade_date=date(2024, 4, 2)), date(2024, 4, 1))   # Tue -> Mon
        self.assertEqual(previous_weekday(trade_date=date(2024, 3, 1)), date(2024, 2, 29))  # Leap year
        self.assertEqual(previous_weekday(trade_date=date(2023, 3, 1)), date(2023, 2, 28))  # Non-leap year
        self.assertEqual(previous_weekday(trade_date=date(2023, 1, 2)), date(2022, 12, 30)) # Year boundary

    def test_western_holiday_gap_aligned_without_row_shift_error(self):
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            wb_path = tmp / "sample_bbg.xlsx"
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "raw"
            ws.append(["Date", "USDCNH", "Date", "USDCNY"])
            ws.append(["#NAME?", 6.5000, "#NAME?", 6.4900])
            # Easter 2022: Good Friday 2022-04-15 -> Bloomberg skips 2022-04-18 row and stamps Mon's rate on Tue 2022-04-19
            ws.append([datetime(2022, 4, 15), 6.3850, datetime(2022, 4, 15), 6.3750])
            ws.append([datetime(2022, 4, 19), 6.3790, datetime(2022, 4, 19), 6.3699])
            wb.save(filename=wb_path)

            cfg_path = tmp / "cfg.yaml"
            cfg_data = {
                "paths": {
                    "source_workbook": str(wb_path),
                    "reference_clock_csv": None,
                    "cleaned_directory": str(tmp / "out"),
                },
                "source": {"sheet_name": "raw", "header_row": 0},
                "series": [
                    {"name": "usdcnh_t173", "date_column": 0, "value_column": 1},
                    {"name": "usdcny_t173", "date_column": 2, "value_column": 3},
                ],
                "spread": {"offshore_series": "usdcnh_t173", "onshore_series": "usdcny_t173"},
                "output": {
                    "csv_filename": "aligned.csv",
                    "xlsx_filename": "aligned.xlsx",
                    "sheet_name": "Aligned",
                },
            }
            with cfg_path.open("w", encoding="utf-8") as handle:
                yaml.safe_dump(cfg_data, handle)

            result = replicate_bloomberg_t173_alignment(config_path=cfg_path, base_directory=tmp)
            rows = result["panel_rows"]
            # Must align to 2022-04-14 (Thu) and 2022-04-18 (Mon), leaving Good Friday 2022-04-15 absent.
            self.assertEqual([r["Date"] for r in rows], [date(2022, 4, 14), date(2022, 4, 18)])
            self.assertAlmostEqual(rows[1]["usdcny_t173"], 6.3699, places=6)
            self.assertAlmostEqual(rows[1]["usdcnh_t173"], 6.3790, places=6)
            self.assertAlmostEqual(rows[1]["cnh_per_cny"], 6.3790 / 6.3699, places=6)
            self.assertAlmostEqual(rows[1]["log_cnh_over_cny"], math.log(6.3790 / 6.3699), places=8)
            self.assertEqual(result["run_record"]["skipped_non_date_rows"], {"usdcnh_t173": 1, "usdcny_t173": 1})

    def test_duplicate_or_non_positive_quotes_fail_clearly(self):
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            wb_path = tmp / "bad.xlsx"
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "raw"
            ws.append(["Date", "USDCNY"])
            ws.append([datetime(2022, 4, 19), -6.3699])
            wb.save(filename=wb_path)

            cfg = {
                "paths": {"source_workbook": wb_path, "reference_clock_csv": None, "cleaned_directory": tmp},
                "source": {"sheet_name": "raw", "header_row": 0},
                "series": ({"name": "usdcny_t173", "date_column": 0, "value_column": 1},),
                "spread": None,
                "verification": None,
                "output": {"csv_filename": "a.csv", "xlsx_filename": "a.xlsx", "sheet_name": "S"},
            }
            with self.assertRaises(CheckFailed):
                align_configured_series(config=cfg)

    def test_pearson_correlation_exact_and_zero_variance_fails(self):
        self.assertAlmostEqual(compute_pearson_correlation(xs=[1.0, 2.0, 3.0], ys=[2.0, 4.0, 6.0]), 1.0, places=12)
        with self.assertRaises(CheckFailed):
            compute_pearson_correlation(xs=[1.0, 1.0, 1.0], ys=[2.0, 3.0, 4.0])


class BloombergT173AlignmentIntegrationTests(unittest.TestCase):
    def test_configured_pipeline_passes_dukascopy_verification_and_repairs_2022_easter(self):
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            result = replicate_bloomberg_t173_alignment(
                config_path=CONFIG_PATH,
                base_directory=CODE_ROOT,
                cleaned_directory_override=tmp,
            )
            self.assertTrue((tmp / "cny_cnh_tokyo1730_aligned.csv").exists())
            self.assertTrue((tmp / "cny_cnh_tokyo1730_aligned.xlsx").exists())
            self.assertTrue((tmp / "run_record.json").exists())

        ver = result["verification"]
        self.assertIsNotNone(ver)
        self.assertEqual(ver["overlap_count"], 2065)
        self.assertEqual(ver["holiday_gap_rows_checked"], 22)
        self.assertLessEqual(ver["mae_pips"], 3.0)
        self.assertLessEqual(ver["max_holiday_gap_diff_pips"], 5.0)
        self.assertGreaterEqual(ver["daily_change_corr"], 0.9995)

        by_date = {r["Date"]: r for r in result["panel_rows"]}
        # Confirm 2022 Easter is placed on 2022-04-18 (not Good Friday 2022-04-15)
        self.assertNotIn(date(2022, 4, 15), by_date)
        self.assertAlmostEqual(by_date[date(2022, 4, 18)]["usdcny_t173"], 6.3699, places=6)
        self.assertAlmostEqual(by_date[date(2022, 4, 18)]["usdcnh_t173"], 6.3790, places=6)

        # Confirm exact match against legacy close rate (new).xlsx Sheet3 on all 1,932 non-Easter-2022 dates (2017-2024)
        wb = openpyxl.load_workbook(filename=LEGACY_CLOSE_PATH, read_only=True, data_only=True)
        try:
            sheet3_rows = list(wb["Sheet3"].iter_rows(values_only=True))[1:]
        finally:
            wb.close()
        matched = 0
        for row in sheet3_rows:
            if row[0] is None or row[1] is None:
                continue
            d = row[0].date() if isinstance(row[0], datetime) else row[0]
            if not (date(2017, 1, 1) <= d <= date(2024, 7, 9)):
                continue
            if d == date(2022, 4, 15):
                continue
            self.assertAlmostEqual(by_date[d]["usdcny_t173"], float(row[1]), places=12)
            matched += 1
        self.assertEqual(matched, 1932)


if __name__ == "__main__":
    unittest.main()
