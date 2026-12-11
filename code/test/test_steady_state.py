import tempfile
import unittest
from pathlib import Path

import yaml

from full_information_equilibrium import CheckFailed, steady_state_equilibrium
from full_information_equilibrium.equilibrium import compute_equilibrium, validate
from full_information_equilibrium.steady_state import (
    compute_steady_state,
    compute_steady_state_given_dollar_reserves,
    exchange_rate_for_dollar_reserves,
    parity_point_at,
    steady_state,
)

CODE_ROOT = Path(__file__).resolve().parents[1]
CONFIG = CODE_ROOT / "config"


class SteadyStateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parameters, _initial, _paths, cls.continuation, _loaded = validate(
            parameters_path=CONFIG / "parameters.yaml",
            initial_conditions_path=CONFIG / "initial-conditions.yaml",
            exogenous_path_path=CONFIG / "exogenous-path.yaml",
        )

    def test_configured_steady_state_matches_reis_targets(self):
        with tempfile.TemporaryDirectory() as directory:
            result = steady_state_equilibrium(
                parameters_path=CONFIG / "parameters.yaml",
                initial_conditions_path=CONFIG / "initial-conditions.yaml",
                exogenous_path_path=CONFIG / "exogenous-path.yaml",
                steady_state_path=CONFIG / "steady-state.yaml",
                output_directory=directory,
            )
            self.assertTrue((Path(directory) / "steady_state.csv").exists())
        row = result["steady_state"]
        record = result["run_record"]
        self.assertTrue(all(item["passed"] for item in record["residuals"]))
        self.assertEqual(record["config"]["steady_state"]["S"], 1)
        self.assertEqual(row["S"], 1)
        self.assertEqual(row["x"], 0.27)
        output = self.parameters["y_NT"] + row["S"] * self.continuation["y_T_bar"]
        self.assertAlmostEqual(row["D"] / output, 0.15, places=12)
        self.assertAlmostEqual(row["d_f"] / row["D"], 0.7, places=12)
        self.assertAlmostEqual(row["M"], 0.0486, places=12)

    def test_reis_wedge_reproduces_his_calibration(self):
        parameters = dict(self.parameters)
        parameters["gamma"] = 0.0020 / parameters["R_dollar"]
        reis_wedge = 0.0152
        reis_deposit_return = (1 - reis_wedge) / parameters["beta"]
        spending = parameters["iota"] * parameters["y_NT"]
        exchange_rate = exchange_rate_for_dollar_reserves(
            dollar_reserves=2.5281,
            endowment=0.2,
            parameters=parameters,
            deposit_return_bar=reis_deposit_return,
            spending=spending,
        )
        self.assertAlmostEqual(exchange_rate, 1.0, delta=2e-4)
        allocation = steady_state(
            exchange_rate=1.0,
            reserve_ratio=0.27,
            endowment=0.2,
            liquidity_coefficient=0.0008,
            parameters=parameters,
            psi_bar=reis_wedge,
            deposit_return_bar=reis_deposit_return,
            spending=spending,
        )
        self.assertAlmostEqual(reis_deposit_return, 1.0045, delta=5e-5)
        self.assertAlmostEqual(allocation["D"] / 1.2, 0.15, delta=2e-3)
        self.assertAlmostEqual(allocation["d_f"] / allocation["D"], 0.7, delta=2e-2)
        self.assertAlmostEqual(allocation["M"], 0.0486, delta=1e-3)
        self.assertAlmostEqual(allocation["B_dollar"], 2.5281, delta=2e-3)

    def test_dynamic_run_from_the_steady_state_stays_there(self):
        row = self._configured()["steady_state"]
        dates = 3
        initial_values = {
            "B_dollar_minus_1": row["B_dollar"],
            "d_foreign_minus_1": row["d_f"],
            "n_minus_1": 0.0,
            "R_deposit_minus_1": row["R_d"],
            "M_minus_1": row["M"],
        }
        paths = {
            "y_T": [self.continuation["y_T_bar"]] * dates,
            "n": [0.0] * dates,
            "mu": [self.continuation["mu_bar"]] * dates,
            "horizon": dates - 1,
        }
        continuation = dict(self.continuation)
        continuation["rho_y"] = 0.0
        continuation["rho_n"] = 0.0
        computed = compute_equilibrium(
            parameters=self.parameters,
            initial_values=initial_values,
            paths=paths,
            continuation=continuation,
        )
        for date in range(dates):
            self.assertAlmostEqual(computed["consumption"][date], row["c_T"], places=12)
            self.assertAlmostEqual(computed["prices_and_deposits"]["S"][date], row["S"], places=12)
            self.assertAlmostEqual(computed["prices_and_deposits"]["d_f"][date], row["d_f"], places=12)
            self.assertAlmostEqual(computed["prices_and_deposits"]["M"][date], row["M"], places=12)
            self.assertAlmostEqual(computed["reserves"]["B_dollar"][date], row["B_dollar"], places=10)
            self.assertAlmostEqual(computed["reserves"]["delta_B_dollar"][date], 0.0, places=10)

    def test_dollar_reserves_recover_the_exchange_rate(self):
        for exchange_rate in (0.95, 1.0, 1.08):
            given_rate = compute_steady_state(
                exchange_rate=exchange_rate,
                reserve_ratio=0.3,
                endowment=self.continuation["y_T_bar"],
                liquidity_coefficient=self.continuation["mu_bar"],
                parameters=self.parameters,
            )["steady_state"]
            given_reserves = compute_steady_state_given_dollar_reserves(
                dollar_reserves=given_rate["B_dollar"],
                reserve_ratio=0.3,
                endowment=self.continuation["y_T_bar"],
                liquidity_coefficient=self.continuation["mu_bar"],
                parameters=self.parameters,
            )["steady_state"]
            self.assertAlmostEqual(given_reserves["S"], exchange_rate, places=12)
            self.assertAlmostEqual(given_reserves["M"], given_rate["M"], places=12)

    def test_pegged_wedge_rises_with_the_reserve_ratio(self):
        wedges = [
            parity_point_at(parameters=self.parameters, reserve_ratio=0.14 + 0.01 * step)[1]
            for step in range(45)
        ]
        self.assertEqual(wedges, sorted(wedges))
        self.assertEqual(len(set(wedges)), len(wedges))

    def test_missing_target_names_the_check_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "steady-state.yaml"
            target.write_text(yaml.safe_dump({"S": None}), encoding="utf-8")
            with self.assertRaises(CheckFailed) as caught:
                steady_state_equilibrium(
                    parameters_path=CONFIG / "parameters.yaml",
                    initial_conditions_path=CONFIG / "initial-conditions.yaml",
                    exogenous_path_path=CONFIG / "exogenous-path.yaml",
                    steady_state_path=target,
                    output_directory=root / "output",
                )
            self.assertIn("no required value is null: S", str(caught.exception))
            self.assertFalse((root / "output" / "steady_state.csv").exists())

    def _configured(self):
        return compute_steady_state(
            exchange_rate=1.0,
            reserve_ratio=self.parameters["x_bar"],
            endowment=self.continuation["y_T_bar"],
            liquidity_coefficient=self.continuation["mu_bar"],
            parameters=self.parameters,
        )


if __name__ == "__main__":
    unittest.main()
