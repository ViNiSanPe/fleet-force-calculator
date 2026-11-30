import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.analysis_service import AnalysisService
from src.exceptions import ValidationError
from src.menu import ApplicationMenu
from src.storage import JSONStorage
from tests.helpers import analysis_input


class TerminalWorkflowTests(unittest.TestCase):
    def test_domain_error_receives_single_cli_prefix(self):
        with tempfile.TemporaryDirectory() as directory:
            menu = ApplicationMenu(AnalysisService(JSONStorage(Path(directory) / "analyses.json")))
            with patch.object(menu, "create", side_effect=ValidationError("Dados inválidos.")), \
                    patch("builtins.input", side_effect=["1", "0"]), \
                    patch("sys.stdout", new_callable=io.StringIO) as output:
                menu.run()
            self.assertIn("[ERRO] Dados inválidos.", output.getvalue())
            self.assertNotIn("[ERRO] [ERRO]", output.getvalue())

    def test_empty_history_uses_warning_prefix(self):
        with tempfile.TemporaryDirectory() as directory:
            menu = ApplicationMenu(AnalysisService(JSONStorage(Path(directory) / "analyses.json")))
            with patch("sys.stdout", new_callable=io.StringIO) as output:
                menu.list_history()
            self.assertIn("[AVISO] Nenhuma análise cadastrada", output.getvalue())

    def test_create_list_exit_and_restart(self):
        answers = [
            "1", "Frota Terminal", "10/2026", "2", "1000", "100",
            "500", "100", "50", "0", "25", "10",
            "2", "0",
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "analyses.json"
            with patch("builtins.input", side_effect=answers), patch("sys.stdout", new_callable=io.StringIO) as output:
                ApplicationMenu(AnalysisService(JSONStorage(path))).run()
            text = output.getvalue()
            self.assertIn("[CRIADO] Análise cadastrada e salva com sucesso", text)
            self.assertIn("Frota Terminal", text)
            self.assertIn("[INFO] Aplicação encerrada", text)

            with patch("builtins.input", side_effect=["2", "0"]), patch("sys.stdout", new_callable=io.StringIO) as restarted_output:
                ApplicationMenu(AnalysisService(JSONStorage(path))).run()
            self.assertIn("Frota Terminal", restarted_output.getvalue())

    def test_consult_update_compare_delete_and_recover(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "analyses.json"
            service = AnalysisService(JSONStorage(path))
            service.create(analysis_input())
            service.create(analysis_input(period="11/2026", distance_km=90000))
            menu = ApplicationMenu(service)

            with patch("sys.stdout", new_callable=io.StringIO) as output:
                with patch("builtins.input", side_effect=["1"]): menu.detail()
                with patch("builtins.input", side_effect=["1", *([""] * 11)]): menu.update()
                with patch("builtins.input", side_effect=["1", "1", "1"]): menu.compare()
                with patch("builtins.input", side_effect=["1", "EXCLUIR"]): menu.delete()

            text = output.getvalue()
            self.assertIn("FLEET FORCE | RELATÓRIO", text)
            self.assertIn("[ATUALIZADO] Análise atualizada com sucesso", text)
            self.assertIn("FLEET FORCE | COMPARAÇÃO HISTÓRICA", text)
            self.assertIn("[EXCLUÍDO] Análise excluída com sucesso", text)
            self.assertEqual(len(AnalysisService(JSONStorage(path)).list_all()), 1)


if __name__ == "__main__": unittest.main()
