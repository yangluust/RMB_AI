from datetime import date, timedelta
import math
from pathlib import Path
import tempfile
import unittest

import numpy as np

from cnh_cny_cpr_spread import (
    CheckFailed,
    MODEL_NAMES,
    detect_cpr_plateaus,
    estimate_direct_wedge_regressions,
    estimate_static_spread_ols,
    ols_within_segment_hac,
    run_cnh_cny_spread_analysis,
    within_segment_lag1_autocorr,
)

CODE_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = CODE_ROOT / "config" / "cnh-cny-cpr-spread.yaml"


def _make_synthetic_spread_rows(
    *,
    count,
    seed=123,
    intercept=0.0001,
    b_cl=0.80,
    b_nt=0.60,
    b_pos=-0.20,
    b_neg=0.35,
    start_date=date(2020, 1, 1),
):
    rng = np.random.default_rng(seed=seed)
    rows = []
    for t in range(count):
        cl_cp = float(rng.normal(0.0, 0.002))
        nt_cp = float(rng.normal(0.0, 0.0015))
        dt_cp = float(rng.normal(0.0, 0.001))
        l_t = float(rng.normal(0.0, 0.0015))
        l_pos = max(l_t, 0.0)
        l_neg = min(l_t, 0.0)
        y = intercept + b_cl * cl_cp + b_nt * nt_cp + b_pos * l_pos + b_neg * l_neg
        rows.append(
            {
                "Date": start_date + timedelta(days=t),
                "next_Date": start_date + timedelta(days=t + 1),
                "y": y,
                "CL/CP": cl_cp,
                "NTt+1/CP": nt_cp,
                "DT/CP": dt_cp,
                "l_t": l_t,
                "l_pos": l_pos,
                "l_neg": l_neg,
            }
        )
    return rows


class CnhCnySpreadUnitTests(unittest.TestCase):
    def test_ols_within_segment_hac_recovers_asymmetric_slopes_and_flags_rank_deficiency(self):
        self.assertEqual(MODEL_NAMES, ("base", "asym_l"))
        rows = _make_synthetic_spread_rows(count=120, seed=7, b_pos=-0.25, b_neg=0.40)
        regimes = {
            "regime_2": (
                {"name": "CL/CP", "source_column": "close"},
                {"name": "NTt+1/CP", "source_column": "St+1NT"},
            ),
            "regime_3": (
                {"name": "CL/CP", "source_column": "close"},
                {"name": "NTt+1/CP", "source_column": "St+1NT"},
                {"name": "DT/CP", "source_column": "StDT"},
            ),
        }
        subperiods = (
            {"segment": 1, "start_date": rows[0]["Date"], "end_date": rows[59]["Date"], "regime": "regime_2"},
            {"segment": 2, "start_date": rows[60]["Date"], "end_date": rows[119]["Date"], "regime": "regime_3"},
        )
        res, _ = estimate_static_spread_ols(
            complete_rows=rows,
            regimes=regimes,
            subperiods=subperiods,
            include_intercept=True,
        )
        self.assertNotIn("dummy_pos", res["by_regime"]["regime_2"])
        asym_r2 = res["by_regime"]["regime_2"]["asym_l"]
        self.assertFalse(asym_r2["rank_deficient"])
        self.assertAlmostEqual(asym_r2["added_terms"]["l_pos"]["coef"], -0.25, places=10)
        self.assertAlmostEqual(asym_r2["added_terms"]["l_neg"]["coef"], 0.40, places=10)
        self.assertAlmostEqual(asym_r2["r2"], 1.0, places=12)

        # Rank-deficient matrix (constant column) is explicitly flagged without silent fallback
        X_bad = np.column_stack([np.ones(20), np.ones(20)])
        y_bad = np.linspace(0.0, 1.0, 20)
        bad_res = ols_within_segment_hac(y=y_bad, X=X_bad)
        self.assertTrue(bad_res["rank_deficient"])
        self.assertEqual(bad_res["rank"], 1)

    def test_within_segment_lag1_autocorr_never_crosses_segment_boundary(self):
        vals = [1.0, -1.0, 1.0, -1.0, -1.0, 1.0, -1.0, 1.0]
        segs = [1, 1, 1, 1, 2, 2, 2, 2]
        res = within_segment_lag1_autocorr(values=vals, seg_ids=segs)
        self.assertEqual(res["n_pairs"], 6)
        self.assertAlmostEqual(res["rho1"], -1.0, places=12)

    def test_static_and_mechanical_residuals_and_direct_wedge_regressions(self):
        rows_r2 = _make_synthetic_spread_rows(
            count=60,
            seed=11,
            intercept=0.0,
            b_cl=0.90,
            b_nt=0.70,
            b_pos=0.0,
            b_neg=0.0,
            start_date=date(2020, 1, 1),
        )
        rows_r3 = _make_synthetic_spread_rows(
            count=60,
            seed=22,
            intercept=-0.0005,
            b_cl=0.90,
            b_nt=0.70,
            b_pos=-0.50,
            b_neg=0.10,
            start_date=date(2020, 3, 1),
        )
        rows = rows_r2 + rows_r3
        regimes = {
            "regime_2": (
                {"name": "CL/CP", "source_column": "close"},
                {"name": "NTt+1/CP", "source_column": "St+1NT"},
            ),
            "regime_3": (
                {"name": "CL/CP", "source_column": "close"},
                {"name": "NTt+1/CP", "source_column": "St+1NT"},
                {"name": "DT/CP", "source_column": "StDT"},
            ),
        }
        subperiods = (
            {"segment": 1, "start_date": rows_r2[0]["Date"], "end_date": rows_r2[-1]["Date"], "regime": "regime_2"},
            {"segment": 2, "start_date": rows_r3[0]["Date"], "end_date": rows_r3[-1]["Date"], "regime": "regime_3"},
        )
        static_res, residual_bundle = estimate_static_spread_ols(
            complete_rows=rows,
            regimes=regimes,
            subperiods=subperiods,
            include_intercept=True,
        )

        mech_beta = static_res["mechanical_regime2_formula"]["beta"]
        self.assertAlmostEqual(mech_beta[0], 0.90, places=10)
        self.assertAlmostEqual(mech_beta[1], 0.70, places=10)

        for seg_id in (1, 2):
            seg_resids = [r["resid_stat"] for r in residual_bundle["static_nine_seg"] if r["seg_id"] == seg_id]
            self.assertAlmostEqual(float(np.mean(seg_resids)), 0.0, places=12)

        aligned_by_date = {r["Date"]: {"log_cnh_over_cny": r["l_t"]} for r in rows}
        bbg_fc = {r["next_Date"]: 7.0 for r in rows}
        bbg_cp = {r["next_Date"]: 7.0 * math.exp(0.0001 * ((idx % 5) - 2)) for idx, r in enumerate(rows)}
        last_d = rows_r3[-1]["next_Date"]
        for k in range(1, 11):
            d_pred = last_d + timedelta(days=k)
            d_real = last_d + timedelta(days=k + 1)
            l_val = 0.001 * (1 if k % 2 == 0 else -1)
            aligned_by_date[d_pred] = {"log_cnh_over_cny": l_val}
            bbg_fc[d_real] = 7.0
            bbg_cp[d_real] = 7.0 * math.exp(-0.5 * max(l_val, 0.0))
        bbg_dummy = {"forecast_by_date": bbg_fc, "cpr_by_date": bbg_cp}
        wedge_res = estimate_direct_wedge_regressions(
            residual_bundle=residual_bundle,
            aligned_by_date=aligned_by_date,
            bloomberg_data=bbg_dummy,
            last_subperiod_end=last_d,
            sensitivity_exclude_segment=2,
            max_predictor_gap_days=14,
        )
        self.assertNotIn("dummy_pos", wedge_res["mechanical_regime2_residual"]["regime_3"])
        mech_r3_asym = wedge_res["mechanical_regime2_residual"]["regime_3"]["asym_l"]
        self.assertAlmostEqual(mech_r3_asym["beta"][0], -0.0005, places=10)
        self.assertAlmostEqual(mech_r3_asym["added_terms"]["l_pos"]["coef"], -0.50, places=10)
        self.assertAlmostEqual(mech_r3_asym["added_terms"]["l_neg"]["coef"], 0.10, places=10)
        self.assertAlmostEqual(mech_r3_asym["r2"], 1.0, places=12)

    def test_detect_cpr_plateaus_identifies_flat_spell_and_excludes_volatile_spell(self):
        start = date(2023, 1, 1)
        dates = [start + timedelta(days=i) for i in range(90)]
        cpr = {}
        fc = {}
        for i, d in enumerate(dates):
            if 25 <= i <= 59:
                cpr[d] = 7.1000 + 0.001 * math.sin(i)
                fc[d] = cpr[d] + 0.1000
            else:
                cpr[d] = 6.9000 + 0.015 * i
                fc[d] = cpr[d]
        result = detect_cpr_plateaus(
            bloomberg_data={"cpr_by_date": cpr, "forecast_by_date": fc},
            plateau_config={
                "start_date": start,
                "window_days": 15,
                "max_range_rmb": 0.020,
                "min_run_days": 20,
                "merge_gap_days": 3,
            },
        )
        self.assertEqual(len(result["plateaus"]), 1)
        p1 = result["plateaus"][0]
        self.assertGreaterEqual(p1["fixing_days"], 20)
        self.assertLessEqual(p1["range_pips"], 200.0)
        self.assertAlmostEqual(p1["mean_wedge_pips"], -1000.0, places=4)

        with self.assertRaises(CheckFailed):
            detect_cpr_plateaus(
                bloomberg_data={"cpr_by_date": {start: 7.1}, "forecast_by_date": {start: 7.1}},
                plateau_config={
                    "start_date": start,
                    "window_days": 20,
                    "max_range_rmb": 0.03,
                    "min_run_days": 20,
                    "merge_gap_days": 5,
                },
            )


class CnhCnySpreadIntegrationTests(unittest.TestCase):
    def test_configured_spread_pipeline_writes_reproducible_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            out = run_cnh_cny_spread_analysis(
                config_path=CONFIG_PATH,
                base_directory=CODE_ROOT,
                output_directory_override=tmp,
            )
            self.assertTrue((tmp / "spread_results.json").exists())
            self.assertTrue((tmp / "run_record.json").exists())

            results = out["results"]
            self.assertNotIn("rolling_oos", results)
            self.assertNotIn("dummy_pos", results["static_ols"]["by_regime"]["regime_3"])

            audit = results["data_audit"]
            self.assertEqual(audit["max_abs_close_vs_usdcny_diff"], 0.0)
            self.assertEqual(audit["nine_segment_spread"]["n_obs"], 1532)

            mech_formula = results["static_ols"]["mechanical_regime2_formula"]
            self.assertFalse(mech_formula["include_intercept"])
            self.assertEqual(mech_formula["n_obs"], 733)

            wedges = results["direct_wedge_regressions"]
            self.assertEqual(wedges["within_subperiod_static_residual"]["all_segments"]["asym_l"]["n_obs"], 1532)
            self.assertEqual(wedges["mechanical_regime2_residual"]["all_segments"]["asym_l"]["n_obs"], 1532)
            self.assertEqual(wedges["mechanical_regime2_residual"]["post_sample"]["asym_l"]["n_obs"], 275)
            self.assertEqual(len(results["plateau_detection"]["plateaus"]), 8)


if __name__ == "__main__":
    unittest.main()
