import unittest

from src.comparison import compare_analyses, compare_values
from src.exceptions import ValidationError
from tests.helpers import record


class ComparisonTests(unittest.TestCase):
    def test_increase(self): self.assertEqual(compare_values(1000, 1200), {"previous": 1000, "current": 1200, "absolute": 200, "percentage": 20, "trend": "Aumentou"})
    def test_decrease(self): self.assertEqual(compare_values(1000, 800)["trend"], "Diminuiu")
    def test_stable(self): self.assertEqual(compare_values(1000, 1000)["trend"], "Estável")
    def test_zero_to_value_has_no_percentage_but_increases(self):
        result = compare_values(0, 500); self.assertIsNone(result["percentage"]); self.assertEqual(result["trend"], "Aumentou")
    def test_both_zero_stable(self):
        result = compare_values(0, 0); self.assertIsNone(result["percentage"]); self.assertEqual(result["trend"], "Estável")
    def test_unavailable_is_not_comparable(self):
        result = compare_values(None, 500); self.assertIsNone(result["absolute"]); self.assertEqual(result["trend"], "Não comparável")
    def test_precision_matches_display(self):
        result = compare_values(1.000, 1.004)
        self.assertEqual(result["trend"], "Estável")
        self.assertAlmostEqual(result["absolute"], 0.004)
        self.assertAlmostEqual(result["percentage"], 0.4)
    def test_non_finite_percentage_rejected(self):
        with self.assertRaises(ValidationError): compare_values(5e-324, 1e308)
    def test_automatic_chronological_order(self):
        result = compare_analyses(record(period="2026-12"), record(period="2026-01"))
        self.assertEqual(result["previous_period"], "2026-01"); self.assertEqual(result["current_period"], "2026-12")
    def test_category_and_context_metrics(self):
        newer = record(period="2026-11", vehicle_count=50, distance_km=90000)
        result = compare_analyses(record(), newer)["metrics"]
        self.assertIn("maintenance", result); self.assertIn("vehicle_count", result); self.assertIn("distance_km", result)
    def test_same_record_rejected(self):
        item = record()
        with self.assertRaises(ValidationError): compare_analyses(item, item)
    def test_different_fleets_rejected(self):
        with self.assertRaises(ValidationError): compare_analyses(record(), record(fleet_name="Outra", period="2026-11"))
    def test_unavailable_unit_indicator(self):
        result = compare_analyses(record(distance_km=0), record(period="2026-11"))["metrics"]["cost_per_km"]
        self.assertEqual(result["trend"], "Não comparável"); self.assertIsNone(result["absolute"])


if __name__ == "__main__": unittest.main()
