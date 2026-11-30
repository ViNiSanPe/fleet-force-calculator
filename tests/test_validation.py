import math
import unittest

from src.exceptions import DuplicateAnalysisError, ValidationError
from src.validation import normalize_fleet_name, normalize_period, validate_analysis_input, validate_records
from tests.helpers import analysis_input, record


class ValidationTests(unittest.TestCase):
    def test_valid_input_is_normalized(self):
        result = validate_analysis_input(analysis_input(fleet_name="  Frota   Ágil "))
        self.assertEqual(result["fleet_name"], "Frota Ágil"); self.assertEqual(result["period"], "2026-10")
    def test_name_identity_ignores_case_accents_and_spaces(self): self.assertEqual(normalize_fleet_name(" FROTA  Ágil "), "frota agil")
    def test_period_formats(self):
        self.assertEqual(normalize_period("01/2026"), "2026-01"); self.assertEqual(normalize_period("2026-12"), "2026-12")
    def test_invalid_periods(self):
        for value in ("2026", "13/2026", "00/2026", "1/2026"):
            with self.subTest(value=value), self.assertRaises(ValidationError): normalize_period(value)
    def test_missing_field(self):
        data = analysis_input(); del data["distance_km"]
        with self.assertRaises(ValidationError): validate_analysis_input(data)
    def test_unexpected_field(self):
        with self.assertRaises(ValidationError): validate_analysis_input(analysis_input(extra=1))
    def test_invalid_vehicle_counts(self):
        for value in (0, -1, 1.5, True, "2"):
            with self.subTest(value=value), self.assertRaises(ValidationError): validate_analysis_input(analysis_input(vehicle_count=value))
    def test_negative_values(self):
        with self.assertRaises(ValidationError): validate_analysis_input(analysis_input(distance_km=-1))
        with self.assertRaises(ValidationError): validate_analysis_input(analysis_input(fuel_consumption_liters=-1))
    def test_invalid_numeric_types(self):
        for value in (True, "10", None):
            with self.subTest(value=value), self.assertRaises(ValidationError): validate_analysis_input(analysis_input(distance_km=value))
    def test_non_finite_values(self):
        for value in (math.nan, math.inf, -math.inf):
            with self.subTest(value=value), self.assertRaises(ValidationError): validate_analysis_input(analysis_input(distance_km=value))
    def test_overflow_during_numeric_conversion(self):
        with self.assertRaises(ValidationError): validate_analysis_input(analysis_input(distance_km=10 ** 400))
        with self.assertRaises(ValidationError): validate_analysis_input(analysis_input(vehicle_count=10 ** 400))
    def test_non_finite_derived_indicator(self):
        costs = analysis_input()["costs"].copy(); costs["fuel"] = 1e308
        with self.assertRaises(ValidationError): validate_analysis_input(analysis_input(distance_km=5e-324, costs=costs))
    def test_expense_categories_must_be_exact(self):
        missing = analysis_input()["costs"].copy(); del missing["other"]
        with self.assertRaises(ValidationError): validate_analysis_input(analysis_input(costs=missing))
        extra = analysis_input()["costs"].copy(); extra["insurance"] = 1
        with self.assertRaises(ValidationError): validate_analysis_input(analysis_input(costs=extra))
    def test_duplicate_ids(self):
        first = record(); second = record(id=first["id"], period="2026-11")
        with self.assertRaises(DuplicateAnalysisError): validate_records([first, second])
    def test_duplicate_fleet_period(self):
        with self.assertRaises(DuplicateAnalysisError): validate_records([record(), record(fleet_name=" frota  comercial ")])


if __name__ == "__main__": unittest.main()
