"""Unit and integration tests for forecast_regressions/code/event_study/run_bbg_event_study.py."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

TEST_DIR = Path(__file__).resolve().parent
CODE_DIR = TEST_DIR.parent
ROOT_DIR = CODE_DIR.parent
EVENT_DIR = CODE_DIR / "event_study"
if str(EVENT_DIR) not in sys.path:
    sys.path.insert(0, str(EVENT_DIR))

from run_bbg_event_study import (  # noqa: E402
    CheckFailed,
    DEFAULT_CONFIG_PATH,
    build_stacked_event_panel,
    estimate_event_study_for_set,
    run_event_study_estimation,
    select_non_overlapping_onsets,
    validate_event_study_config,
)


class BbEventStudyUnitTests(unittest.TestCase):
    def test_select_non_overlapping_onsets_enforces_min_gap(self) -> None:
        kept = select_non_overlapping_onsets(event_indices=[10, 14, 20, 21, 25, 35], min_gap_days=11)
        self.assertEqual(kept, [10, 21, 35])

    def test_synthetic_event_study_recovers_step_and_passes_parallel_trends(self) -> None:
        rng = np.random.default_rng(20261224)
        n_days = 160
        dates = pd.date_range("2019-01-02", periods=n_days, freq="B")
        event_positions = [30, 65, 100, 130]
        companies = ["BankA", "BankB", "BankC", "BankD", "BankE"]
        comp_fe = {"BankA": 0.01, "BankB": -0.01, "BankC": 0.02, "BankD": 0.0, "BankE": -0.02}

        rows = []
        event_set_post = set()
        for ep in event_positions:
            for k in range(1, 11):
                event_set_post.add(ep + k)

        for d_idx, d in enumerate(dates):
            q = f"{d.year}Q{(d.month - 1) // 3 + 1}"
            step = 0.05 if d_idx in event_set_post else 0.0
            for comp in companies:
                for hbin in (1, 2):
                    noise = float(rng.normal(0.0, 0.002))
                    du = comp_fe[comp] + 0.005 * hbin + step + noise
                    dd = 0.01 + float(rng.normal(0.0, 0.002))
                    y_val = 20.0 * step + float(rng.normal(0.0, 0.2))
                    rows.append(
                        {
                            "date": d,
                            "company": comp,
                            "target_id": f"T{hbin}",
                            "decision_quarter": q,
                            "horizon_bin": hbin,
                            "D": 1 if abs(y_val) > 0.25 else 0,
                            "Du": du,
                            "Dd": dd,
                            "Dminus": du - dd,
                            "Y": y_val,
                        }
                    )
        panel = pd.DataFrame(rows)
        stacked = build_stacked_event_panel(
            panel_df=panel,
            daily_dates=list(dates),
            event_positions=event_positions,
            window_pre_days=10,
            window_post_days=10,
        )
        res = estimate_event_study_for_set(
            stacked_df=stacked,
            n_events=len(event_positions),
            window_pre_days=10,
            window_post_days=10,
            reference_event_time=-1,
            outcomes=["Du", "Dd", "Dminus", "Y"],
            fixed_effects=["company", "decision_quarter", "horizon_bin"],
            cluster_column="date",
            absorb_tolerance=1e-10,
            absorb_max_iter=500,
        )
        self.assertTrue(res["fe_regression_computed"])
        du_fe = res["fe_event_study"]["Du"]
        # Cumulative path is anchored to 0 at k = -1 and sums exact 10-day post step (~0.50)
        cum_map = {pt["k"]: pt["cum_beta"] for pt in du_fe["cumulative_path"]}
        self.assertAlmostEqual(cum_map[-1], 0.0, places=12)
        self.assertAlmostEqual(cum_map[10], 0.50, delta=0.02)
        self.assertAlmostEqual(du_fe["post_summary"]["avg_post_1_10_minus_avg_pre"], 0.05, delta=0.005)
        self.assertGreater(du_fe["parallel_trends"]["linear_pre_p"], 0.05)

    def test_invalid_config_fails_clearly_without_writing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "bad.json"
            bad_cfg = json.loads(DEFAULT_CONFIG_PATH.read_text(encoding="utf-8"))
            bad_cfg["event_definition"]["kappa_threshold"] = -1.0
            cfg_path.write_text(json.dumps(bad_cfg), encoding="utf-8")
            with self.assertRaises(CheckFailed):
                validate_event_study_config(config_path=cfg_path, base_directory=ROOT_DIR, require_inputs=False)


class BbEventStudyIntegrationTests(unittest.TestCase):
    def test_configured_event_study_matches_section8_sample_and_writes_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_cfg = json.loads(DEFAULT_CONFIG_PATH.read_text(encoding="utf-8"))
            out_json = Path(tmp) / "bbg_event_study.json"
            tmp_cfg["paths"]["result_output"] = str(out_json)
            cfg_path = Path(tmp) / "cfg.json"
            cfg_path.write_text(json.dumps(tmp_cfg), encoding="utf-8")

            payload = run_event_study_estimation(config_path=cfg_path, base_directory=ROOT_DIR)
            self.assertTrue(out_json.exists())
            self.assertEqual(payload["sample_audit"]["n_analysis_rows"], 162110)
            self.assertEqual(payload["sample_audit"]["n_analysis_dates"], 873)
            self.assertEqual(len(payload["events"]["daily_lrv_258"]), 1)
            self.assertEqual(payload["events"]["daily_lrv_258"][0]["date"], "2019-08-28")
            self.assertEqual(len(payload["events"]["daily_sd_258_neg"]), 30)
            self.assertEqual(len(payload["events"]["daily_sd_258_pos"]), 2)
            self.assertEqual(payload["events"]["cum_spell_258_summary"]["unique_crossing_dates_neg"], 24)
            self.assertTrue(payload["studies"]["daily_sd_258_neg_all"]["fe_regression_computed"])
            self.assertTrue(payload["studies"]["daily_sd_258_neg_clean"]["fe_regression_computed"])
            self.assertTrue(payload["studies"]["cum_spell_258_neg_all_dates"]["fe_regression_computed"])


if __name__ == "__main__":
    unittest.main()
