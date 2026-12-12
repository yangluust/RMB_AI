import unittest

from full_information_equilibrium.comparative_statics import (
    exchange_rate_against_reserves,
    exchange_rate_against_rho,
    load_baseline,
    narrow_money_against_dollar_reserves,
)


class ComparativeStaticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = load_baseline()
        cls.steady_state = cls.baseline["steady_state"]

    def test_exchange_rate_moves_when_dollar_reserves_are_held_fixed(self):
        points = exchange_rate_against_reserves(
            baseline=self.baseline,
            reserve_ratios=[0.2, 0.27, 0.45],
        )
        self.assertEqual([point["x"] for point in points], [0.2, 0.27, 0.45])
        target = self.steady_state["B_dollar"]
        self.assertTrue(all(abs(point["B_dollar"] - target) < 1e-10 for point in points))
        narrow_money = [point["M"] for point in points]
        exchange_rates = [point["S"] for point in points]
        self.assertEqual(narrow_money, sorted(narrow_money))
        self.assertEqual(exchange_rates, sorted(exchange_rates, reverse=True))
        self.assertGreater(max(exchange_rates) - min(exchange_rates), 1e-4)
        self.assertAlmostEqual(points[1]["S"], self.steady_state["S"], places=12)
        self.assertAlmostEqual(points[1]["M"], self.steady_state["M"], places=12)

    def test_dollar_reserves_move_when_the_exchange_rate_is_held_fixed(self):
        points = narrow_money_against_dollar_reserves(
            baseline=self.baseline,
            reserve_ratios=[0.2, 0.27, 0.45],
        )
        self.assertTrue(all(point["S"] == self.steady_state["S"] for point in points))
        narrow_money = [point["M"] for point in points]
        dollar_reserves = [point["B_dollar"] for point in points]
        self.assertEqual(narrow_money, sorted(narrow_money))
        self.assertEqual(dollar_reserves, sorted(dollar_reserves, reverse=True))
        self.assertGreater(max(dollar_reserves) - min(dollar_reserves), 1e-3)
        self.assertAlmostEqual(points[1]["B_dollar"], self.steady_state["B_dollar"], places=12)

    def test_rho_curve_holds_the_liquidity_scale_and_dollar_reserves(self):
        configured_rho = self.baseline["parameters"]["rho"]
        points = exchange_rate_against_rho(
            baseline=self.baseline,
            rhos=[40, configured_rho, 150, 300],
        )
        self.assertEqual([point["rho"] for point in points], [40, configured_rho, 150, 300])
        liquidity_scale = self.steady_state["lambda"]
        self.assertTrue(all(abs(point["lambda"] - liquidity_scale) < 1e-9 for point in points))
        target = self.steady_state["B_dollar"]
        self.assertTrue(all(abs(point["B_dollar"] - target) < 1e-10 for point in points))
        self.assertAlmostEqual(points[1]["S"], self.steady_state["S"], places=8)
        self.assertAlmostEqual(points[1]["x"], 0.27, places=8)
        self.assertEqual([point["x"] for point in points], sorted(point["x"] for point in points))
        exchange_rates = [point["S"] for point in points]
        self.assertEqual(exchange_rates, sorted(exchange_rates, reverse=True))
        wedges = [point["psi"] for point in points]
        self.assertEqual(wedges, sorted(wedges))
        one_minus_beta = 1 - self.baseline["parameters"]["beta"]
        liquidity_costs = [point["psi"] - point["x"] * one_minus_beta for point in points]
        self.assertEqual(liquidity_costs, sorted(liquidity_costs, reverse=True))

    def test_rho_below_the_peg_is_left_off_the_curve(self):
        points = exchange_rate_against_rho(
            baseline=self.baseline,
            rhos=[15, self.baseline["parameters"]["rho"]],
        )
        self.assertEqual([point["rho"] for point in points], [self.baseline["parameters"]["rho"]])

    def test_out_of_range_reserve_ratios_are_left_off_the_curve(self):
        points = narrow_money_against_dollar_reserves(
            baseline=self.baseline,
            reserve_ratios=[0.05, 0.27, 0.95],
        )
        self.assertEqual([point["x"] for point in points], [0.27])


if __name__ == "__main__":
    unittest.main()
