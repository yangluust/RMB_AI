"""Known-answer tests for segment-local in-sample warm-up filling."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest

import numpy as np
import pandas as pd

from test_regime_training_windows import fixture


ROOT = Path(__file__).resolve().parents[1]
CODE = ROOT / "(preset)Cumulative Fixing Deviation between two adjustments/code/run_in_sample_filled_pipeline.py"
SPEC = importlib.util.spec_from_file_location("filled_fd_pipeline", CODE)
FILLED = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(FILLED)
SHARED = FILLED.SHARED


class InSampleFilling(unittest.TestCase):
    def test_nonzero_known_residuals_and_coefficients(self) -> None:
        data, config = fixture()
        data = data.iloc[:35].copy()
        t = np.arange(35, dtype=float)
        data["close_gap_log"] = t * 0.001
        data["overnight_gap_log"] = t ** 2 * 0.00001
        # [1,-3,3,-1] is orthogonal to a constant, t and t^2.
        error = np.zeros(35)
        error[:4] = np.array([1.0, -3.0, 3.0, -1.0]) * 0.0001
        data["actual_fixing_change_log"] = 0.002 + 0.4 * data.close_gap_log + 0.7 * data.overnight_gap_log + error
        result = SHARED.fit_daily_residuals(data=data, config=config, warmup_policy="initial_window_in_sample")
        warmup = result.loc[result.residual_origin.eq("in_sample_warmup")]
        np.testing.assert_allclose(warmup.market_residual_fd_log, error[:30], atol=1e-12)
        np.testing.assert_allclose(warmup.coef_constant, 0.002, atol=1e-12)
        np.testing.assert_allclose(warmup.coef_close_gap_log, 0.4, atol=1e-10)
        np.testing.assert_allclose(warmup.coef_overnight_gap_log, 0.7, atol=1e-10)
        self.assertTrue(warmup.market_residual_fd_log.abs().max() > 0.0)

    def test_repeated_regime_uses_its_own_initial_fit(self) -> None:
        data, config = fixture()
        result = SHARED.fit_daily_residuals(data=data, config=config, warmup_policy="initial_window_in_sample")
        self.assertEqual(result.groupby("regime_segment_id").size().to_dict(), {1: 35, 2: 35, 3: 35})
        warmup = result.loc[result.residual_origin.eq("in_sample_warmup")]
        self.assertEqual(warmup.groupby("regime_segment_id").size().to_dict(), {1: 30, 2: 30, 3: 30})
        late = warmup.loc[warmup.regime_segment_id.eq(3)]
        np.testing.assert_allclose(late.coef_close_gap_log, 5.0, atol=1e-10)
        np.testing.assert_allclose(late.coef_overnight_gap_log, -4.0, atol=1e-10)
        self.assertTrue(late.training_first_fixing_date.eq(data.next_fixing_date.iloc[70]).all())

    def test_source_gaps_remain_unfilled_and_do_not_count(self) -> None:
        data, config = fixture()
        data.loc[[0, 8, 80], "transition_usable"] = False
        result = SHARED.fit_daily_residuals(data=data, config=config, warmup_policy="initial_window_in_sample")
        self.assertFalse(result.fixing_date.isin(data.loc[[0, 8, 80], "next_fixing_date"]).any())
        first = result.loc[result.regime_segment_id.eq(1) & result.residual_origin.eq("in_sample_warmup")]
        self.assertEqual(len(first), 30)
        self.assertTrue(first.training_first_fixing_date.eq(data.next_fixing_date.iloc[1]).all())
        self.assertTrue(first.training_last_fixing_date.eq(data.next_fixing_date.iloc[31]).all())

    def test_short_segment_missing_but_exact_window_filled(self) -> None:
        data, config = fixture()
        short = SHARED.fit_daily_residuals(data=data.iloc[:99], config=config, warmup_policy="initial_window_in_sample")
        self.assertFalse(short.regime_segment_id.eq(3).any())
        exact = SHARED.fit_daily_residuals(data=data.iloc[:100], config=config, warmup_policy="initial_window_in_sample")
        late = exact.loc[exact.regime_segment_id.eq(3)]
        self.assertEqual(len(late), 30)
        self.assertTrue(late.residual_origin.eq("in_sample_warmup").all())

    def test_rolling_outputs_identical_to_gap_version(self) -> None:
        data, config = fixture()
        strict = SHARED.fit_daily_residuals(data=data, config=config)
        filled = SHARED.fit_daily_residuals(data=data, config=config, warmup_policy="initial_window_in_sample")
        rolling = filled.loc[filled.residual_origin.eq("out_of_sample_rolling"), strict.columns]
        pd.testing.assert_frame_equal(rolling.reset_index(drop=True), strict, check_dtype=False)

    def test_information_dates_distinguish_future_and_current_training(self) -> None:
        data, config = fixture()
        result = SHARED.fit_daily_residuals(data=data, config=config, warmup_policy="initial_window_in_sample")
        first = result.loc[result.regime_segment_id.eq(1)].reset_index(drop=True)
        self.assertTrue(first.loc[:29, "training_includes_current"].eq(1).all())
        self.assertTrue(first.loc[:28, "training_uses_future_realizations"].eq(1).all())
        self.assertEqual(first.loc[29, "training_uses_future_realizations"], 0)
        self.assertTrue(first.loc[:29, "residual_available_fixing_date"].eq(data.next_fixing_date.iloc[29]).all())
        self.assertTrue(first.loc[30:, "training_includes_current"].eq(0).all())
        self.assertTrue(first.loc[30:, "residual_available_fixing_date"].eq(first.loc[30:, "fixing_date"]).all())

    def test_interval_fill_count_includes_all_origins_without_filling_source_gap(self) -> None:
        dates = pd.date_range("2020-01-01", periods=5)
        daily = pd.DataFrame({"fixing_date": dates[[0, 1, 3, 4]],
                              "residual_origin": ["in_sample_warmup", "in_sample_warmup", "out_of_sample_rolling", "out_of_sample_rolling"]})
        panel = pd.DataFrame({"date": dates, "fixing_day_index": np.arange(5),
                              "previous_forecast_reset_fixing_day_index": [np.nan, 0, 0, 0, 0]})
        FILLED.add_interval_fill_counts(panel=panel, daily=daily)
        self.assertTrue(pd.isna(panel.market_residual_interval_in_sample_days_tm1.iloc[0]))
        self.assertEqual(panel.market_residual_interval_in_sample_days_tm1.iloc[4], 1)
        self.assertEqual(panel.market_residual_interval_uses_in_sample_tm1.iloc[4], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
