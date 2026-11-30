import tempfile
import unittest
from pathlib import Path

from src.analysis_service import AnalysisService
from src.comparison import compare_analyses
from src.storage import JSONStorage
from tests.helpers import analysis_input


class PersistentWorkflowTests(unittest.TestCase):
    def test_crud_comparison_and_restart_workflow(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data" / "analyses.json"
            first_service = AnalysisService(JSONStorage(path))
            october = first_service.create(analysis_input())
            november = first_service.create(analysis_input(period="11/2026", distance_km=90000))

            restarted = AnalysisService(JSONStorage(path))
            self.assertEqual(len(restarted.list_all()), 2)
            updated = restarted.update(november["id"], analysis_input(period="11/2026", vehicle_count=42, distance_km=90000))
            comparison = compare_analyses(restarted.get(october["id"]), updated)
            self.assertEqual(comparison["current_period"], "2026-11")
            self.assertEqual(comparison["metrics"]["vehicle_count"]["trend"], "Aumentou")

            restarted.delete(october["id"])
            final_restart = AnalysisService(JSONStorage(path))
            self.assertEqual([item["id"] for item in final_restart.list_all()], [november["id"]])


if __name__ == "__main__": unittest.main()
