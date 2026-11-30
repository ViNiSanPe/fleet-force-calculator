import math
import unittest

from src.calculations import (calculate_average_consumption, calculate_average_cost_per_vehicle,
    calculate_cost_distribution, calculate_cost_per_km, calculate_fuel_cost_per_km,
    calculate_total_cost, find_highest_cost_category)


class CalculationsTests(unittest.TestCase):
    def setUp(self):
        self.costs = {"fuel": 54000, "maintenance": 18000, "tolls": 12000, "fines": 3000, "taxes": 8000, "other": 2000}

    def test_total_cost(self): self.assertEqual(calculate_total_cost(self.costs), 97000)
    def test_cost_per_vehicle(self): self.assertEqual(calculate_average_cost_per_vehicle(97000, 40), 2425)
    def test_unit_metrics(self):
        self.assertAlmostEqual(calculate_cost_per_km(97000, 85000), 1.14117647)
        self.assertAlmostEqual(calculate_average_consumption(85000, 9500), 8.94736842)
        self.assertAlmostEqual(calculate_fuel_cost_per_km(54000, 85000), 0.63529411)
    def test_zero_distance_is_unavailable(self):
        self.assertIsNone(calculate_cost_per_km(10, 0)); self.assertIsNone(calculate_fuel_cost_per_km(10, 0))
    def test_zero_cost_with_distance_is_valid(self):
        self.assertEqual(calculate_cost_per_km(0, 10), 0); self.assertEqual(calculate_fuel_cost_per_km(0, 10), 0)
    def test_zero_liters_is_unavailable(self): self.assertIsNone(calculate_average_consumption(10, 0))
    def test_zero_total_distribution_is_unavailable(self): self.assertEqual(calculate_cost_distribution({"fuel": 0}, 0), {"fuel": None})
    def test_distribution_and_highest(self):
        distribution = calculate_cost_distribution(self.costs, 97000)
        self.assertAlmostEqual(sum(distribution.values()), 100); self.assertEqual(find_highest_cost_category(self.costs), ("fuel", 54000))
    def test_all_zero_has_no_highest(self): self.assertIsNone(find_highest_cost_category({"fuel": 0}))
    def test_invalid_denominators(self):
        with self.assertRaises(ValueError): calculate_average_cost_per_vehicle(10, 0)
        with self.assertRaises(ValueError): calculate_cost_per_km(10, -1)
    def test_total_cost_overflow_rejected(self):
        with self.assertRaises(ValueError): calculate_total_cost({"fuel": 1e308, "maintenance": 1e308})
    def test_non_finite_values_rejected(self):
        for value in (math.nan, math.inf, -math.inf):
            with self.subTest(value=value), self.assertRaises(ValueError): calculate_total_cost({"fuel": value})


if __name__ == "__main__": unittest.main()
