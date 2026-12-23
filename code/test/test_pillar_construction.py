from datetime import date, datetime
from pathlib import Path
import tempfile
import unittest

import openpyxl

from pillar_construction import (
    CheckFailed,
    compute_rescaled_basket_index,
    construct_pillars,
    merge_and_align_market_series,
    replicate_pillar_construction,
)
from pillar_construction.pipeline import PILLAR_COLUMNS

CODE_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = CODE_ROOT.parent
CONFIG_PATH = CODE_ROOT / "config" / "pillar-construction.yaml"
LEGACY_PILLAR_PATH = (
    REPO_ROOT
    / "Xilei_HKAM_Liquidity_Extend_to2024"
    / "1.deviation&regression"
    / "new_pillar1724.xlsx"
)


class PillarConstructionUnitTests(unittest.TestCase):
    def test_rescaling_preserves_continuity_across_weight_update(self):
        fx_quotes = {
            date(2019, 12, 30): (1.10, 108.0),
            date(2019, 12, 31): (1.12, 109.0),
            date(2020, 1, 2): (1.12, 109.0),
        }
        weights = {
            2019: (0.6, 0.4),
            2020: (0.5, 0.5),
        }
        rescaled, multipliers = compute_rescaled_basket_index(
            fx_quotes=fx_quotes,
            weights_by_year=weights,
            rescale_anchors={2020: date(2019, 12, 31)},
            years=(2019, 2020),
            tolerance=1e-12,
        )
        # Because 2020-01-02 has identical FX quotes to anchor 2019-12-31, rescaled Xt must match exactly.
        self.assertEqual(multipliers[2019], 1.0)
        self.assertAlmostEqual(rescaled[date(2020, 1, 2)], rescaled[date(2019, 12, 31)], places=12)

    def test_missing_anchor_raises_check_failed(self):
        fx_quotes = {
            date(2019, 12, 31): (1.12, None),
            date(2020, 1, 2): (1.12, 109.0),
        }
        with self.assertRaises(CheckFailed):
            compute_rescaled_basket_index(
                fx_quotes=fx_quotes,
                weights_by_year={2019: (0.6, 0.4), 2020: (0.5, 0.5)},
                rescale_anchors={2020: date(2019, 12, 31)},
                years=(2019, 2020),
                tolerance=1e-12,
            )

    def test_holiday_move_and_continuous_year_boundary_pillars(self):
        d_hol = date(2020, 12, 25)
        d_tgt = date(2020, 12, 28)
        d_end = date(2020, 12, 31)
        d_nxt = date(2021, 1, 4)

        xt_830 = {d_hol: None, d_tgt: 10.0, d_end: 10.5, d_nxt: 10.8}
        xt_1730 = {d_hol: 10.2, d_tgt: None, d_end: 10.6, d_nxt: 10.9}
        s_cp = {d_tgt: 6.50, d_end: 6.52, d_nxt: 6.54}
        close = {d_tgt: 6.51, d_end: 6.53, d_nxt: 6.55}

        aligned = merge_and_align_market_series(
            xt_830=xt_830,
            xt_1730=xt_1730,
            s_cp_by_date=s_cp,
            close_by_date=close,
            holiday_moves=((d_hol, d_tgt),),
        )
        self.assertEqual([r["Date"] for r in aligned], [d_tgt, d_end, d_nxt])
        self.assertEqual(aligned[0]["Xt1730"], 10.2)

        w_usd = {2020: 0.2159, 2021: 0.1879498246}
        pillars = construct_pillars(aligned_rows=aligned, w_usd=w_usd, tolerance=1e-12)
        # 2020-12-31 -> 2021-01-04 uses 2020's w_usd continuously.
        row_end = pillars[1]
        k_2020 = 1.0 - 0.2159
        self.assertAlmostEqual(row_end["day_change"], (10.6 / 10.5) ** k_2020, places=12)
        self.assertAlmostEqual(row_end["night_change"], (10.8 / 10.6) ** k_2020, places=12)
        self.assertAlmostEqual(
            row_end["Sbart+1"],
            6.52 * row_end["day_change"] * row_end["night_change"],
            places=12,
        )
        # Final row has None pillars.
        self.assertIsNone(pillars[-1]["day_change"])
        self.assertIsNone(pillars[-1]["night_change"])
        self.assertIsNone(pillars[-1]["Sbart+1"])


class PillarConstructionReplicationTests(unittest.TestCase):
    def test_matches_legacy_new_pillar1724_and_fills_2020_12_31(self):
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            result = replicate_pillar_construction(
                config_path=CONFIG_PATH,
                base_directory=CODE_ROOT,
                cleaned_directory_override=tmp,
            )
            self.assertTrue((tmp / "xt_830_rescaled.xlsx").exists())
            self.assertTrue((tmp / "xt_1730_rescaled.xlsx").exists())
            self.assertTrue((tmp / "xt_aligned_cleaned.xlsx").exists())
            self.assertTrue((tmp / "new_pillar1724.xlsx").exists())
            self.assertTrue((tmp / "run_record.json").exists())

        rebuilt = result["pillar_rows"]
        rebuilt_by_date = {r["Date"]: r for r in rebuilt}
        wb = openpyxl.load_workbook(filename=LEGACY_PILLAR_PATH, read_only=False, data_only=True)
        try:
            legacy_rows = list(wb.active.iter_rows(values_only=True))[1:]
        finally:
            wb.close()

        # Restoring 2022-04-18 (+1) and extending close through 2024-08-15 (+27) yields 1,811 + 28 = 1,839 rows.
        self.assertEqual(len(legacy_rows), 1811)
        self.assertEqual(len(rebuilt), 1839)
        self.assertIn(date(2022, 4, 18), rebuilt_by_date)
        self.assertAlmostEqual(rebuilt_by_date[date(2022, 4, 18)]["close"], 6.3699, places=12)
        self.assertEqual(rebuilt[-1]["Date"], date(2024, 8, 15))
        self.assertIsNone(rebuilt[-1]["day_change"])

        split_date = date(2020, 12, 31)
        pre_easter_2022 = date(2022, 4, 14)
        legacy_last_date = date(2024, 7, 9)
        checked_legacy = 0
        for leg in legacy_rows:
            leg_date = leg[0].date() if isinstance(leg[0], datetime) else leg[0]
            self.assertIn(leg_date, rebuilt_by_date)
            row = rebuilt_by_date[leg_date]

            if leg_date == split_date:
                # Raw columns match legacy exactly; pillars are now computed continuously using w_usd(2020).
                for idx, col in enumerate(("Xt830", "Xt1730", "S_CP", "close"), start=1):
                    self.assertAlmostEqual(row[col], float(leg[idx]), places=12)
                for col in ("day_change", "night_change", "StDT", "St+1NT", "Sbart+1"):
                    self.assertIsNotNone(row[col])
                next_row = rebuilt_by_date[date(2021, 1, 4)]
                k_2020 = 1.0 - 0.2159
                self.assertAlmostEqual(row["day_change"], (row["Xt1730"] / row["Xt830"]) ** k_2020, places=12)
                self.assertAlmostEqual(row["night_change"], (next_row["Xt830"] / row["Xt1730"]) ** k_2020, places=12)
                continue

            if leg_date == pre_easter_2022:
                # Raw columns and day_change match legacy; night_change now targets restored 2022-04-18.
                for idx, col in enumerate(("Xt830", "Xt1730", "S_CP", "close", "day_change"), start=1):
                    self.assertAlmostEqual(row[col], float(leg[idx]), places=11)
                next_row = rebuilt_by_date[date(2022, 4, 18)]
                k_2022 = 1.0 - 0.1988
                self.assertAlmostEqual(row["night_change"], (next_row["Xt830"] / row["Xt1730"]) ** k_2022, places=12)
                continue

            if leg_date == legacy_last_date:
                # Raw columns match legacy; pillars are now populated because 2024-07-10..2024-08-15 are present.
                for idx, col in enumerate(("Xt830", "Xt1730", "S_CP", "close"), start=1):
                    self.assertAlmostEqual(row[col], float(leg[idx]), places=12)
                for col in ("day_change", "night_change", "StDT", "St+1NT", "Sbart+1"):
                    self.assertIsNotNone(row[col])
                continue

            for idx, col in enumerate(PILLAR_COLUMNS[1:], start=1):
                leg_val = leg[idx]
                if leg_val is None:
                    self.assertIsNone(row[col], msg=f"Mismatch None on {leg_date} col {col}")
                else:
                    self.assertIsNotNone(row[col], msg=f"Unexpected None on {leg_date} col {col}")
                    self.assertAlmostEqual(row[col], float(leg_val), places=11, msg=f"Mismatch on {leg_date} col {col}")
            checked_legacy += 1

        self.assertEqual(checked_legacy, 1808)


if __name__ == "__main__":
    unittest.main()
