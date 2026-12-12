import math
import tempfile
import unittest
from pathlib import Path

import yaml

from full_information_equilibrium import CheckFailed, full_information_equilibrium
from full_information_equilibrium.equilibrium import tails

CODE_ROOT = Path(__file__).resolve().parents[1]
CONFIG = CODE_ROOT / "config"


class EquilibriumTests(unittest.TestCase):
    def test_reis_configuration_passes(self):
        with tempfile.TemporaryDirectory() as directory:
            result = full_information_equilibrium(
                parameters_path=CONFIG / "parameters.yaml",
                initial_conditions_path=CONFIG / "initial-conditions.yaml",
                exogenous_path_path=CONFIG / "exogenous-path.yaml",
                output_directory=directory,
            )
        record = result["run_record"]
        self.assertEqual(record["cost_option"], "reis_fitted")
        self.assertEqual(record["horizon"], 0)
        self.assertTrue(record["budget_residual"]["passed"])
        self.assertTrue(all(item["passed"] for item in record["residuals"]))
        row = result["paths"][0]
        for column in ("c_T", "S", "E", "d_h", "d_f", "D", "M", "R_d"):
            self.assertGreater(row[column], 0)
        self.assertEqual(row["E"], 1.0)
        self.assertEqual(row["x"], 0.27)

    def test_tails_match_a_long_sum(self):
        beta = 1 / 1.02
        discount = 1 / 1.02
        gamma = 0.002
        rho_y = 0.4
        rho_n = 0.3
        y_bar = 0.2
        y_T = [0.2, 0.25, 0.18, 0.22]
        noise = [0.0, 0.05, -0.02, 0.01]
        parameters = {"beta": beta, "gamma": gamma}
        continuation = {
            "rho_y": rho_y,
            "y_T_bar": y_bar,
            "rho_n": rho_n,
            "rho_mu": 0.0,
            "mu_bar": 1.0,
        }
        paths = {"y_T": y_T, "n": noise, "mu": [0.1] * 4, "horizon": 3}
        endowment_sum, noise_sum = tails(
            paths=paths,
            continuation=continuation,
            parameters=parameters,
            discount=discount,
        )
        brute_endowment = 0.0
        brute_noise = 0.0
        for date in range(8000):
            if date <= 3:
                level_y = y_T[date]
                level_n = noise[date]
            else:
                step = date - 3
                level_y = y_bar + rho_y**step * (y_T[-1] - y_bar)
                level_n = rho_n**step * noise[-1]
            brute_endowment += discount**date * (level_y + gamma)
            brute_noise += beta**date * level_n
        self.assertAlmostEqual(endowment_sum, brute_endowment, places=10)
        self.assertAlmostEqual(noise_sum, brute_noise, places=10)

    def test_missing_value_names_the_check_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write_option_a(root=root, beta=None)
            with self.assertRaises(CheckFailed) as caught:
                full_information_equilibrium(
                    parameters_path=root / "parameters.yaml",
                    initial_conditions_path=root / "initial-conditions.yaml",
                    exogenous_path_path=root / "exogenous-path.yaml",
                    output_directory=root / "output",
                )
            self.assertIn("no required value is null", str(caught.exception))
            self.assertIn("beta", str(caught.exception))
            self.assertFalse((root / "output" / "paths.csv").exists())

    def test_option_a_stationary_consumption(self):
        beta = 0.99
        iota = 0.25
        y_NT = 1.0
        gamma = 0.01
        r_dollar = 1 / beta
        x_bar = 0.3
        y_T = 0.2
        s_minus_1 = 1.0
        spending = iota * y_NT
        sqrt_beta = math.sqrt(beta)
        psi_bar = (1 - sqrt_beta) * (1 + x_bar * sqrt_beta)
        deposit_return = (1 / beta) * (1 - psi_bar)
        consumption_level = spending / s_minus_1
        foreign_deposits = gamma * r_dollar / (r_dollar - deposit_return) * s_minus_1
        foreign_position = foreign_deposits
        dollar_reserves = (
            y_T
            - consumption_level
            + (consumption_level / spending) * foreign_position * (1 - deposit_return)
        ) / (1 - r_dollar)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write_option_a(
                root=root,
                beta=beta,
                iota=iota,
                y_NT=y_NT,
                gamma=gamma,
                r_dollar=r_dollar,
                x_bar=x_bar,
                y_T=y_T,
                foreign_deposits=foreign_deposits,
                deposit_return=deposit_return,
                dollar_reserves=dollar_reserves,
                dates=3,
            )
            result = full_information_equilibrium(
                parameters_path=root / "parameters.yaml",
                initial_conditions_path=root / "initial-conditions.yaml",
                exogenous_path_path=root / "exogenous-path.yaml",
                output_directory=root / "output",
            )
        for row in result["paths"]:
            self.assertAlmostEqual(row["c_T"], consumption_level, places=12)
            self.assertAlmostEqual(row["B_dollar"], dollar_reserves, places=10)

    def _write_option_a(
        self,
        *,
        root,
        beta,
        iota=0.25,
        y_NT=1.0,
        gamma=0.01,
        r_dollar=1 / 0.99,
        x_bar=0.3,
        y_T=0.2,
        foreign_deposits=0.2,
        deposit_return=1.01,
        dollar_reserves=1.0,
        dates=1,
    ):
        parameters = {
            "beta": beta,
            "iota": iota,
            "y_NT": y_NT,
            "gamma": gamma,
            "R_dollar": r_dollar,
            "x_bar": x_bar,
            "phi": {
                "family": "rational_zero_reserve_lambda",
                "lambda_1": None,
                "lambda_3": None,
                "rho": None,
            },
            "solver": {
                "absolute_residual_tolerance": 1.0e-12,
                "scaled_residual_tolerance": 1.0e-10,
            },
        }
        initial = {
            "B_dollar_minus_1": dollar_reserves,
            "S_minus_1": None,
            "d_foreign_minus_1": foreign_deposits,
            "n_minus_1": 0.0,
            "R_deposit_minus_1": deposit_return,
            "M_minus_1": 0.1,
        }
        exogenous = {
            "observations": [
                {"t": date, "y_T": y_T, "n": 0.0, "mu": 0.01} for date in range(dates)
            ],
            "continuation": {
                "rho_y": 0.0,
                "y_T_bar": y_T,
                "rho_n": 0.0,
                "rho_mu": 0.0,
                "mu_bar": 0.01,
            },
        }
        for name, payload in (
            ("parameters.yaml", parameters),
            ("initial-conditions.yaml", initial),
            ("exogenous-path.yaml", exogenous),
        ):
            (root / name).write_text(yaml.safe_dump(payload), encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
