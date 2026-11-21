"""Check restart behavior and known residuals when a regime label recurs."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
CODE = ROOT / "(preset)Cumulative Fixing Deviation between two adjustments/code/run_strict_pipeline.py"
SPEC = importlib.util.spec_from_file_location("strict_fd_pipeline", CODE)
PIPELINE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PIPELINE)


def fixture() -> tuple[pd.DataFrame, dict]:
    """Three 35-observation segments; the two R2 segments have different slopes."""
    days = pd.date_range("2020-01-01", periods=105, freq="D")
    fixing = days + pd.Timedelta(days=1)
    config = {
        "rolling_window": 30,
        "regime_rules": [
            {"label": "R2", "end_date": fixing[34].date().isoformat()},
            {"label": "R3", "end_date": fixing[69].date().isoformat()},
            {"label": "R2", "end_date": fixing[104].date().isoformat()},
        ],
        "regime_x_columns": {
            "R2": ["close_gap_log", "overnight_gap_log"],
            "R3": ["close_gap_log", "overnight_gap_log", "daytime_gap_log"],
        },
    }
    rng = np.random.default_rng(seed=20261007)
    x = rng.normal(loc=0.0, scale=0.01, size=(105, 3))
    y = np.empty(105)
    y[:35] = 0.001 + x[:35, :2] @ np.array([0.4, 0.6])
    y[35:70] = 0.002 + x[35:70] @ np.array([0.7, 0.2, 0.3])
    y[70:] = -0.003 + x[70:, :2] @ np.array([5.0, -4.0])
    data = pd.DataFrame({
        "Date": days, "next_fixing_date": fixing, "workbook_next_date": fixing,
        "transition_usable": True, "date_alignment_status": "aligned",
        "actual_fixing_change_log": y,
        "close_gap_log": x[:, 0], "overnight_gap_log": x[:, 1],
        "daytime_gap_log": x[:, 2], "basket_gap_log": x[:, 1] + x[:, 2],
        "S_CP": 1.0, "next_fixing_usdcny": np.exp(y), "close": np.exp(x[:, 0]),
        "St+1NT": np.exp(x[:, 1]), "StDT": np.exp(x[:, 2]),
        "Sbart+1": np.exp(x[:, 1] + x[:, 2]),
    })
    data["regime_segment_id"] = data["next_fixing_date"].map(
        lambda date: PIPELINE.regime_segment_for(date, config["regime_rules"])
    )
    data["regime"] = data["regime_segment_id"].map({1: "R2", 2: "R3", 3: "R2"})
    return data, config


class ContinuousRegimeWindows(unittest.TestCase):
    def test_repeated_label_restarts_and_recovers_known_coefficients(self) -> None:
        data, config = fixture()
        result = PIPELINE.fit_daily_residuals(data=data, config=config)
        self.assertEqual(result.groupby("regime_segment_id").size().to_dict(), {1: 5, 2: 5, 3: 5})
        late = result.loc[result.regime_segment_id.eq(3)]
        self.assertEqual(late.fixing_date.min(), data.next_fixing_date.iloc[100])
        self.assertTrue(late.training_first_fixing_date.ge(data.next_fixing_date.iloc[70]).all())
        np.testing.assert_allclose(late.coef_close_gap_log, 5.0, atol=1e-10)
        np.testing.assert_allclose(late.coef_overnight_gap_log, -4.0, atol=1e-10)
        np.testing.assert_allclose(result.market_residual_fd_log, 0.0, atol=1e-12)

    def test_unusable_rows_do_not_count_toward_new_segment_warmup(self) -> None:
        data, config = fixture()
        data.loc[[80, 90], "transition_usable"] = False
        result = PIPELINE.fit_daily_residuals(data=data, config=config)
        late = result.loc[result.regime_segment_id.eq(3)]
        self.assertEqual(len(late), 3)
        self.assertEqual(late.fixing_date.min(), data.next_fixing_date.iloc[102])
        self.assertTrue(result.training_observations.eq(30).all())
        self.assertTrue(result.training_last_fixing_date.lt(result.fixing_date).all())

    def test_short_recurring_segment_cannot_borrow_old_history(self) -> None:
        data, config = fixture()
        result = PIPELINE.fit_daily_residuals(data=data.iloc[:100], config=config)
        self.assertFalse(result.regime_segment_id.eq(3).any())

    def test_boundaries_distinguish_recurring_labels_and_missing_dates(self) -> None:
        _, config = fixture()
        rules = config["regime_rules"]
        boundary = pd.Timestamp(rules[0]["end_date"])
        self.assertEqual(PIPELINE.regime_segment_for(boundary, rules), 1)
        self.assertEqual(PIPELINE.regime_segment_for(boundary + pd.Timedelta(days=1), rules), 2)
        self.assertEqual(PIPELINE.regime_segment_for(pd.Timestamp(rules[2]["end_date"]), rules), 3)
        self.assertIsNone(PIPELINE.regime_segment_for(pd.Timestamp(rules[-1]["end_date"]) + pd.Timedelta(days=1), rules))
        self.assertIsNone(PIPELINE.regime_segment_for(pd.NaT, rules))


if __name__ == "__main__":
    unittest.main(verbosity=2)
