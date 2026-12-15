import copy
import tempfile
import unittest
from pathlib import Path

import numpy as np
import yaml

from full_information_equilibrium import CheckFailed
from full_information_equilibrium.equilibrium import OPTION_A, OPTION_B
from second_best_policy import (
    INFORMATION_SETS,
    POLICIES,
    build_first_order_system,
    check_time_consistency,
    compute_expected_losses,
    compute_full_information_impulse,
    cost_derivatives_at_parity,
    run_policy_path,
    second_best_policy,
    simulate_and_check_paths,
    solve_markov_perfect,
    validate_inputs,
)

CODE_ROOT = Path(__file__).resolve().parents[1]
CONFIG = CODE_ROOT / "config"


def _complex_step(*, fn, at):
    step = 1.0e-30
    return fn(complex(at, step)).imag / step


class SecondBestPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parameters, cls.continuation, cls.steady, cls.settings, _loaded = validate_inputs(
            parameters_path=CONFIG / "parameters.yaml",
            initial_conditions_path=CONFIG / "initial-conditions.yaml",
            exogenous_path_path=CONFIG / "exogenous-path.yaml",
            steady_state_path=CONFIG / "steady-state.yaml",
            second_best_path=CONFIG / "second-best.yaml",
        )
        cls.system = build_first_order_system(
            parameters=cls.parameters,
            continuation=cls.continuation,
            steady=cls.steady,
            persistence=cls.settings["persistence_cases"][0],
            relative_sd=cls.settings["relative_sd"],
        )
        cls.mpe = solve_markov_perfect(
            system=cls.system, tolerance=cls.settings["tolerances"]["gap"]
        )

    def test_analytical_cost_derivatives_match_complex_step_for_both_options(self):
        # Option B (configured)
        lam = self.steady["lambda"]
        x_bar = self.steady["x"]
        l1 = self.parameters["lambda_1"]
        l3 = self.parameters["lambda_3"]
        rho = self.parameters["rho"]
        beta = self.parameters["beta"]

        phi_b = lambda x: lam * (1 - x) ** l3
        phi_x_b = lambda x: -rho * lam * x * (1 - x) ** l1
        psi_b = lambda x: phi_b(x) - x * phi_x_b(x)
        psi_bar_b = lambda x: (1 - beta) * (x + (1 - x) ** (l3 - l1) / (rho * x))
        phi_xx, psi_x, zeta = cost_derivatives_at_parity(
            parameters=self.parameters, x_bar=x_bar, lam=lam
        )
        self.assertAlmostEqual(phi_xx, _complex_step(fn=phi_x_b, at=x_bar), places=13)
        self.assertAlmostEqual(psi_x, _complex_step(fn=psi_b, at=x_bar), places=13)
        self.assertAlmostEqual(zeta, _complex_step(fn=psi_bar_b, at=x_bar), places=13)

        # Option A
        params_a = dict(self.parameters, family=OPTION_A)
        lam_a = (1 - beta**0.5) / (1 - x_bar * beta**0.5)
        phi_a = lambda x: lam_a * (1 - x) ** 2 / (1 - lam_a * x)
        phi_x_a = lambda x: -(1 - ((1 - lam_a) / (1 - lam_a * x)) ** 2)
        psi_a = lambda x: phi_a(x) - x * phi_x_a(x)
        psi_bar_a = lambda x: (1 - beta**0.5) * (1 + x * beta**0.5)
        phi_xx_a, psi_x_a, zeta_a = cost_derivatives_at_parity(
            parameters=params_a, x_bar=x_bar, lam=lam_a
        )
        self.assertAlmostEqual(phi_xx_a, _complex_step(fn=phi_x_a, at=x_bar), places=13)
        self.assertAlmostEqual(psi_x_a, _complex_step(fn=psi_a, at=x_bar), places=13)
        self.assertAlmostEqual(psi_x_a, -x_bar * phi_xx_a, places=13)
        self.assertAlmostEqual(zeta_a, _complex_step(fn=psi_bar_a, at=x_bar), places=13)

    def test_riccati_bounds_limit_and_monotonicity_in_theta_0(self):
        self.assertGreater(self.mpe.lam, 0.0)
        self.assertLess(self.mpe.lam, 1.0)
        self.assertGreater(self.mpe.phi, 1.0)
        self.assertGreater(self.mpe.value_coef, 1.0 / (self.system.R - 1.0))

        # Monotonicity in theta_0: larger theta_0 lowers lambda and raises phi and P.
        lambdas, phis, values = [], [], []
        for theta_0 in (0.0, 0.1, 0.3, 0.5, 1.0):
            stub = copy.copy(self.system)
            stub.theta_0 = theta_0
            sol = solve_markov_perfect(system=stub, tolerance=1.0e-12)
            lambdas.append(sol.lam)
            phis.append(sol.phi)
            values.append(sol.value_coef)
        self.assertEqual(lambdas[0], 1.0)
        self.assertEqual(phis[0], 1.0)
        self.assertAlmostEqual(values[0], 1.0 / (self.system.R - 1.0), places=12)
        self.assertEqual(lambdas, sorted(lambdas, reverse=True))
        self.assertEqual(phis, sorted(phis))
        self.assertEqual(values, sorted(values))

    def test_market_clearing_matches_closed_forms_for_all_policies(self):
        small_settings = copy.deepcopy(self.settings)
        small_settings["path_check"]["periods"] = 60
        checks = simulate_and_check_paths(
            system=self.system, mpe=self.mpe, settings=small_settings
        )
        self.assertEqual(len(checks), len(INFORMATION_SETS) * len(POLICIES))
        self.assertTrue(all(item["passed"] for item in checks))

    def test_time_consistency_holds_for_mpe_and_fails_for_sb0(self):
        small_settings = copy.deepcopy(self.settings)
        small_settings["time_consistency"]["random_periods"] = 15
        small_settings["time_consistency"]["quiet_periods"] = 1200
        results = check_time_consistency(
            system=self.system, mpe=self.mpe, settings=small_settings
        )
        mpe_rows = [r for r in results if r["policy"] == "MPE"]
        sb0_rows = [r for r in results if r["policy"] == "SB-0"]
        self.assertEqual(len(mpe_rows), 2)
        self.assertEqual(len(sb0_rows), 2)
        for row in mpe_rows:
            self.assertLess(abs(row["first_derivative"]), 1.0e-12)
            self.assertGreater(row["second_derivative"], 0.0)
        for row in sb0_rows:
            self.assertAlmostEqual(row["pv_change"], -self.system.theta_0, places=10)
            self.assertNotAlmostEqual(row["first_derivative"], 0.0, places=12)

    def test_commitment_strictly_improves_on_sb0_loss(self):
        small_settings = copy.deepcopy(self.settings)
        small_settings["loss_horizon"] = 300
        small_settings["monte_carlo"]["paths"] = 30
        small_settings["monte_carlo"]["periods"] = 40
        loss_rows, _mc = compute_expected_losses(
            system=self.system, mpe=self.mpe, settings=small_settings
        )
        for info in INFORMATION_SETS:
            for w in small_settings["basis_weights"]:
                subset = {
                    r["policy"]: r["policy_loss_x1e6"]
                    for r in loss_rows
                    if r["information"] == info and r["basis_weight"] == w
                }
                self.assertLess(subset["SB-C"], subset["SB-0"])

    def test_invalid_config_raises_check_failed_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bad = yaml.safe_load((CONFIG / "second-best.yaml").read_text(encoding="utf-8"))
            bad["persistence_cases"][0]["rho_y"] = 1.0
            bad_path = root / "second-best.yaml"
            bad_path.write_text(yaml.safe_dump(bad), encoding="utf-8")
            with self.assertRaises(CheckFailed):
                second_best_policy(
                    parameters_path=CONFIG / "parameters.yaml",
                    initial_conditions_path=CONFIG / "initial-conditions.yaml",
                    exogenous_path_path=CONFIG / "exogenous-path.yaml",
                    steady_state_path=CONFIG / "steady-state.yaml",
                    second_best_path=bad_path,
                    output_directory=root / "output",
                )
            self.assertFalse((root / "output" / "losses.csv").exists())

    def test_full_information_impulse_satisfies_first_order_conditions(self):
        tol = self.settings["tolerances"]["gap"]
        for persistence in self.settings["persistence_cases"]:
            sys_case = build_first_order_system(
                parameters=self.parameters,
                continuation=self.continuation,
                steady=self.steady,
                persistence=persistence,
                relative_sd=self.settings["relative_sd"],
            )
            for idx in range(3):
                shock_vec = np.zeros(3, dtype=float)
                shock_vec[idx] = sys_case.sd[idx]
                records = compute_full_information_impulse(
                    system=sys_case,
                    shock_vec=shock_vec,
                    dates=self.settings["impulse_dates"],
                    tolerance=tol,
                )
                self.assertEqual(len(records), self.settings["impulse_dates"])
                self.assertTrue(all(r["E_hat"] == 0.0 for r in records))

    def test_end_to_end_pipeline_writes_outputs_and_record(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            small_cfg = yaml.safe_load((CONFIG / "second-best.yaml").read_text(encoding="utf-8"))
            small_cfg["persistence_cases"] = [small_cfg["persistence_cases"][0]]
            small_cfg["path_check"]["periods"] = 40
            small_cfg["loss_horizon"] = 200
            small_cfg["monte_carlo"]["paths"] = 20
            small_cfg["monte_carlo"]["periods"] = 30
            small_cfg["time_consistency"]["random_periods"] = 12
            small_cfg["time_consistency"]["quiet_periods"] = 1200
            small_cfg["sign_scan"]["rho_y"] = [0.9]
            small_cfg["sign_scan"]["rho_n"] = [0.5]
            small_cfg["sign_scan"]["sd_ratios"] = [1.0]
            cfg_path = root / "second-best.yaml"
            cfg_path.write_text(yaml.safe_dump(small_cfg), encoding="utf-8")
            out_dir = root / "output"
            result = second_best_policy(
                parameters_path=CONFIG / "parameters.yaml",
                initial_conditions_path=CONFIG / "initial-conditions.yaml",
                exogenous_path_path=CONFIG / "exogenous-path.yaml",
                steady_state_path=CONFIG / "steady-state.yaml",
                second_best_path=cfg_path,
                output_directory=out_dir,
            )
            for name in (
                "losses.csv",
                "impulses.csv",
                "first_date_rules.csv",
                "sign_scan.csv",
                "run_record.json",
            ):
                self.assertTrue((out_dir / name).exists(), msg=f"missing {name}")
            self.assertIn("timestamp_utc", result["run_record"])
            self.assertIn("second_best", result["run_record"]["config"])
            ss = result["run_record"]["steady_state"]
            for key in ("c_T", "S", "E", "B_dollar", "M", "D"):
                self.assertGreater(ss[key], 0.0)
            policies_in_impulses = {row["policy"] for row in result["impulses"]}
            self.assertEqual(policies_in_impulses, {"FI", *POLICIES})
            self.assertIn("B", result["impulses"][0])
            self.assertIn("M", result["impulses"][0])


if __name__ == "__main__":
    unittest.main()
