import io
import unittest
from unittest.mock import patch

from src.comparison import compare_analyses
from src.input import read_nonnegative_float
from src.input import collect_fleet_data
from src.exceptions import OperationCancelled
from src.menu import read_menu_option, select_record
from src.report import build_comparison_report, build_history_report, build_report, format_currency
from tests.helpers import record


class ReportTests(unittest.TestCase):
    def test_brazilian_currency(self): self.assertEqual(format_currency(1234567.8), "R$ 1.234.567,80")
    def test_complete_report(self):
        report = build_report(record()); self.assertIn("Frota Comercial", report); self.assertIn("R$ 97.000,00", report); self.assertIn("55,67%", report)
    def test_zero_distance_report(self):
        report = build_report(record(distance_km=0)); self.assertIn("Custo por quilômetro: Indisponível (0 km informado)", report); self.assertNotIn("R$ 0,00/km", report)
    def test_zero_total_report(self):
        costs = {key: 0 for key in record()["costs"]}; report = build_report(record(costs=costs))
        self.assertIn("Indisponível (custo total zero)", report)
    def test_empty_history(self): self.assertEqual(build_history_report([]), "Nenhuma análise cadastrada no histórico.")
    def test_history_summary(self):
        report = build_history_report([record()]); self.assertIn("10/2026", report); self.assertIn("40 veículos", report); self.assertIn("R$ 97.000,00", report)
    def test_comparison_report(self):
        report = build_comparison_report(compare_analyses(record(), record(period="2026-11")))
        self.assertIn("10/2026", report); self.assertIn("11/2026", report); self.assertIn("Estável", report)
    def test_base_zero_message(self):
        zero = {key: 0 for key in record()["costs"]}; report = build_comparison_report(compare_analyses(record(costs=zero), record(period="2026-11")))
        self.assertIn("Indisponível (base zero)", report)
    def test_unavailable_indicator_message_is_not_base_zero(self):
        report = build_comparison_report(compare_analyses(record(), record(period="2026-11", distance_km=0)))
        self.assertIn("Indisponível (indicador não disponível)", report)
    def test_decimal_comma_input(self):
        with patch("builtins.input", return_value="12,5"): self.assertEqual(read_nonnegative_float(""), 12.5)
    def test_invalid_menu_option_then_valid(self):
        with patch("builtins.input", side_effect=["x", "7", "2"]), patch("sys.stdout", new_callable=io.StringIO) as output:
            self.assertEqual(read_menu_option(), "2"); self.assertIn("[ERRO] Opção inválida", output.getvalue())
    def test_empty_selection_does_not_ask(self):
        with patch("builtins.input") as mocked, patch("sys.stdout", new_callable=io.StringIO):
            self.assertIsNone(select_record([])); mocked.assert_not_called()
    def test_selection_cancellation(self):
        with patch("builtins.input", return_value="0"), patch("sys.stdout", new_callable=io.StringIO) as output:
            self.assertIsNone(select_record([record()]))
        self.assertIn("[CANCELADO]", output.getvalue())
    def test_data_collection_cancellation(self):
        with patch("builtins.input", return_value="0"), patch("sys.stdout", new_callable=io.StringIO), self.assertRaises(OperationCancelled):
            collect_fleet_data()


if __name__ == "__main__": unittest.main()
