import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.analysis_service import AnalysisService
from src.menu import ApplicationMenu
from src.storage import JSONStorage


class TerminalWorkflowTests(unittest.TestCase):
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
            self.assertIn("Análise cadastrada e persistida com sucesso", text)
            self.assertIn("Frota Terminal", text)
            self.assertIn("Aplicação encerrada", text)

            with patch("builtins.input", side_effect=["2", "0"]), patch("sys.stdout", new_callable=io.StringIO) as restarted_output:
                ApplicationMenu(AnalysisService(JSONStorage(path))).run()
            self.assertIn("Frota Terminal", restarted_output.getvalue())


if __name__ == "__main__": unittest.main()
