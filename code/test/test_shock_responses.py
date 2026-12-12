import tempfile
import unittest
from pathlib import Path

import yaml

from full_information_equilibrium import CheckFailed, shock_responses
from full_information_equilibrium.equilibrium import validate
from full_information_equilibrium.shock_responses import (
    RESPONSE_VARIABLES,
    SHOCKS,
    compute_shock_responses,
    shock_response,
    shock_settings,
)
from full_information_equilibrium.steady_state import (
    compute_steady_state,
    steady_state_target,
)

CODE_ROOT = Path(__file__).resolve().parents[1]
CONFIG = CODE_ROOT / "config"
HORIZON = 12


class ShockResponseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parameters, _initial, _paths, cls.continuation, _loaded = validate(
            parameters_path=CONFIG / "parameters.yaml",
            initial_conditions_path=CONFIG / "initial-conditions.yaml",
            exogenous_path_path=CONFIG / "exogenous-path.yaml",
        )
        exchange_rate, _loaded_target = steady_state_target(
            steady_state_path=CONFIG / "steady-state.yaml",
        )
        cls.steady_state = compute_steady_state(
            exchange_rate=exchange_rate,
            reserve_ratio=cls.parameters["x_bar"],
            endowment=cls.continuation["y_T_bar"],
            liquidity_coefficient=cls.continuation["mu_bar"],
            parameters=cls.parameters,
        )["steady_state"]
        cls.dollar_return = cls.parameters["R_dollar"]
        cls.spending = cls.parameters["iota"] * cls.parameters["y_NT"]
        cls.theta_0 = cls.steady_state["R_d"] * cls.steady_state["d_f"] / cls.spending
        cls.theta = (cls.dollar_return - 1) / cls.dollar_return * cls.theta_0

    def test_configured_run_matches_the_closed_forms(self):
        settings, _loaded = shock_settings(shock_responses_path=CONFIG / "shock-responses.yaml")
        with tempfile.TemporaryDirectory() as directory:
            result = self._run(shock_responses_path=CONFIG / "shock-responses.yaml", output_directory=directory)
            self.assertTrue((Path(directory) / "responses.csv").exists())
        record = result["run_record"]
        cases = record["cases"]
        self.assertEqual(len(cases), len(SHOCKS) * len(settings["persistence"]))
        self.assertEqual(
            len(result["responses"]),
            len(cases) * (settings["horizon"] + 1),
        )
        for case in cases:
            self.assertAlmostEqual(case["theta_0"], self.theta_0, places=12)
            self.assertTrue(case["budget_residual"]["passed"])
            self.assertEqual(
                len(case["residuals"]),
                len(RESPONSE_VARIABLES) * (settings["horizon"] + 1),
            )
            self.assertTrue(all(item["passed"] for item in case["residuals"]))

    def test_zero_innovation_returns_the_steady_state(self):
        for shock in SHOCKS:
            response = self._response(shock=shock, innovation=0.0, persistence=0.9)
            for variable in (*SHOCKS, *RESPONSE_VARIABLES):
                for value in response[variable]:
                    self.assertAlmostEqual(value, 0.0, places=12)

    def test_household_liquidity_shock_moves_only_deposits_and_cnh_reserves(self):
        innovation = 0.01 * self.continuation["mu_bar"]
        persistence = 0.6
        response = self._response(shock="mu", innovation=innovation, persistence=persistence)
        for variable in ("c_T", "S", "d_f", "B_dollar", "A", "delta_B_dollar"):
            for value in response[variable]:
                self.assertAlmostEqual(value, 0.0, places=12)
        for date in range(HORIZON + 1):
            household_deposits = persistence**date * innovation / self.steady_state["psi"]
            self.assertAlmostEqual(response["d_h"][date], household_deposits, places=12)
            self.assertAlmostEqual(
                response["M"][date],
                self.steady_state["x"] * household_deposits,
                places=12,
            )
        self.assertAlmostEqual(
            response["delta_M"][0],
            self.steady_state["x"] * response["d_h"][0],
            places=12,
        )

    def test_endowment_shock_matches_source_11(self):
        innovation = 0.01 * self.continuation["y_T_bar"]
        for persistence in (0.0, 0.5, 0.9):
            response = self._response(shock="y_T", innovation=innovation, persistence=persistence)
            consumption_response = response["c_T"][0]
            source_consumption = (
                (self.dollar_return - 1)
                / (self.dollar_return - persistence)
                * innovation
                / (1 + self.theta)
            )
            self.assertAlmostEqual(consumption_response, source_consumption, places=12)
            self.assertTrue(
                all(abs(value - consumption_response) < 1e-12 for value in response["c_T"])
            )
            saved_share = (1 - persistence) / (self.dollar_return - persistence)
            source_purchase = saved_share * innovation - self.theta_0 * consumption_response
            self.assertAlmostEqual(
                response["delta_B_dollar"][0] - source_purchase,
                self.theta * consumption_response,
                places=12,
            )
            for date in range(1, HORIZON + 1):
                self.assertAlmostEqual(
                    response["delta_B_dollar"][date],
                    saved_share * persistence**date * innovation,
                    places=12,
                )
            consumption = self.steady_state["c_T"] + consumption_response
            self.assertAlmostEqual(
                response["delta_M"][0],
                -self.steady_state["x"] * self.steady_state["d_f"] * consumption_response / consumption,
                places=12,
            )
            self.assertLess(response["delta_M"][0], 0)
            self.assertLess(response["S"][0], 0)

    def test_endowment_shock_satisfies_source_10(self):
        innovation = 0.01 * self.continuation["y_T_bar"]
        persistence = 0.7
        response = self._response(shock="y_T", innovation=innovation, persistence=persistence)
        annuity = (self.dollar_return - 1) / (self.dollar_return - persistence)
        for date in range(HORIZON + 1):
            permanent_income = (
                self.continuation["y_T_bar"] + annuity * persistence**date * innovation
            )
            net_assets_previous = self.steady_state["A"] + (
                response["A"][date - 1] if date >= 1 else 0.0
            )
            consumption_innovation = response["c_T"][0] if date == 0 else 0.0
            self.assertAlmostEqual(
                self.steady_state["c_T"] + response["c_T"][date],
                permanent_income
                + (self.dollar_return - 1) * net_assets_previous
                + self.parameters["gamma"] * self.dollar_return
                - self.theta * consumption_innovation,
                places=12,
            )

    def test_impact_reserve_purchase_changes_sign_at_high_persistence(self):
        innovation = 0.01 * self.continuation["y_T_bar"]
        threshold = 1 / (1 + self.theta)
        below = self._response(shock="y_T", innovation=innovation, persistence=threshold - 0.005)
        above = self._response(shock="y_T", innovation=innovation, persistence=threshold + 0.005)
        self.assertGreater(below["delta_B_dollar"][0], 0)
        self.assertLess(above["delta_B_dollar"][0], 0)
        self.assertLess(below["delta_M"][0], 0)
        self.assertLess(above["delta_M"][0], 0)

    def test_noise_shock_matches_source_8_up_to_the_wedge_income(self):
        innovation = 0.01 * self.steady_state["D"]
        for persistence in (0.0, 0.9):
            response = self._response(shock="n", innovation=innovation, persistence=persistence)
            consumption_response = response["c_T"][0]
            consumption = self.steady_state["c_T"] + consumption_response
            dollar_inflow = innovation * consumption / self.spending
            wedge_income = (
                (self.dollar_return - 1)
                / (self.dollar_return - persistence)
                * self.steady_state["psi"]
                * dollar_inflow
                / (1 + self.theta)
            )
            self.assertGreater(consumption_response, 0)
            self.assertAlmostEqual(consumption_response, wedge_income, places=12)
            self.assertAlmostEqual(
                response["delta_B_dollar"][0],
                dollar_inflow - (1 + self.theta_0) * consumption_response,
                places=12,
            )
            self.assertAlmostEqual(
                response["delta_M"][0],
                self.steady_state["x"] * (innovation + response["d_f"][0]),
                places=12,
            )
            self.assertLess(abs(response["delta_B_dollar"][0] / dollar_inflow - 1), 2e-3)
            self.assertLess(
                abs(response["delta_M"][0] / (self.steady_state["x"] * innovation) - 1),
                2e-3,
            )

    def test_growth_away_from_one_names_the_check(self):
        parameters = dict(self.parameters)
        parameters["R_dollar"] = 1.03
        settings, _loaded = shock_settings(shock_responses_path=CONFIG / "shock-responses.yaml")
        with self.assertRaises(CheckFailed) as caught:
            compute_shock_responses(
                settings=settings,
                steady_state_row=self.steady_state,
                continuation=self.continuation,
                parameters=parameters,
            )
        self.assertIn("beta R$=1", str(caught.exception))

    def test_missing_setting_names_the_check_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            settings = yaml.safe_load((CONFIG / "shock-responses.yaml").read_text(encoding="utf-8"))
            settings["relative_innovation"]["n"] = None
            path = root / "shock-responses.yaml"
            path.write_text(yaml.safe_dump(settings), encoding="utf-8")
            with self.assertRaises(CheckFailed) as caught:
                self._run(shock_responses_path=path, output_directory=root / "output")
            self.assertIn("no required value is null: relative_innovation.n", str(caught.exception))
            self.assertFalse((root / "output" / "responses.csv").exists())

    def _run(self, *, shock_responses_path, output_directory):
        return shock_responses(
            parameters_path=CONFIG / "parameters.yaml",
            initial_conditions_path=CONFIG / "initial-conditions.yaml",
            exogenous_path_path=CONFIG / "exogenous-path.yaml",
            steady_state_path=CONFIG / "steady-state.yaml",
            shock_responses_path=shock_responses_path,
            output_directory=output_directory,
        )

    def _response(self, *, shock, innovation, persistence):
        return shock_response(
            shock=shock,
            innovation=innovation,
            persistence=persistence,
            horizon=HORIZON,
            steady_state_row=self.steady_state,
            continuation=self.continuation,
            parameters=self.parameters,
        )["response"]


if __name__ == "__main__":
    unittest.main()
