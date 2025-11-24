import unittest

from app.logic.costing import estimate_costs


class CostingTests(unittest.TestCase):
    def test_estimate_costs_uses_fallbacks(self):
        costs = estimate_costs(
            total_distance_km=500,
            nights=2,
            days=3,
            travelers=2,
            country_mix=["ZZ"],
            season_month=6,
            fuel_baselines={},
            cost_baselines={},
        )
        self.assertGreater(costs.total_eur_min, 0)
        self.assertGreater(costs.total_eur_max, costs.total_eur_min)


if __name__ == "__main__":
    unittest.main()
