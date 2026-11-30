import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.analysis_service import AnalysisService
from src.exceptions import AnalysisNotFoundError, DuplicateAnalysisError, StorageError, ValidationError
from src.storage import JSONStorage
from tests.helpers import analysis_input


class AnalysisServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.path = Path(self.temp.name) / "analyses.json"; self.service = AnalysisService(JSONStorage(self.path))
    def tearDown(self): self.temp.cleanup()
    def test_create_and_get(self):
        created = self.service.create(analysis_input()); self.assertEqual(self.service.get(created["id"]), created)
    def test_list_is_grouped_and_chronological(self):
        self.service.create(analysis_input(period="11/2026")); self.service.create(analysis_input(period="09/2026"))
        self.assertEqual([item["period"] for item in self.service.list_all()], ["2026-09", "2026-11"])
    def test_create_prevents_normalized_duplicate(self):
        self.service.create(analysis_input())
        with self.assertRaises(DuplicateAnalysisError): self.service.create(analysis_input(fleet_name=" frota  COMERCIAL "))
    def test_update_preserves_identity_and_creation(self):
        created = self.service.create(analysis_input()); updated = self.service.update(created["id"], analysis_input(distance_km=100))
        self.assertEqual(updated["id"], created["id"]); self.assertEqual(updated["created_at"], created["created_at"]); self.assertEqual(updated["distance_km"], 100)
    def test_update_recalculates_indicators(self):
        created = self.service.create(analysis_input()); self.service.update(created["id"], analysis_input(distance_km=0))
        self.assertIsNone(self.service.get_with_indicators(created["id"])["indicators"]["cost_per_km"])
    def test_update_prevents_duplicate_pair(self):
        first = self.service.create(analysis_input()); self.service.create(analysis_input(period="11/2026"))
        with self.assertRaises(DuplicateAnalysisError): self.service.update(first["id"], analysis_input(period="11/2026"))
    def test_delete_preserves_unrelated_records(self):
        first = self.service.create(analysis_input()); second = self.service.create(analysis_input(period="11/2026")); self.service.delete(first["id"])
        self.assertEqual(self.service.list_all(), [second])
    def test_deleted_record_does_not_reappear(self):
        created = self.service.create(analysis_input()); self.service.delete(created["id"])
        self.assertEqual(AnalysisService(JSONStorage(self.path)).list_all(), [])
    def test_missing_records(self):
        with self.assertRaises(AnalysisNotFoundError): self.service.get("missing")
        with self.assertRaises(AnalysisNotFoundError): self.service.update("missing", analysis_input())
        with self.assertRaises(AnalysisNotFoundError): self.service.delete("missing")
    def test_failed_create_is_not_reported_or_persisted(self):
        with patch.object(self.service.storage, "save", side_effect=StorageError("failed")), self.assertRaises(StorageError): self.service.create(analysis_input())
        self.assertEqual(self.service.list_all(), [])
    def test_invalid_derived_create_preserves_storage(self):
        existing = self.service.create(analysis_input()); before = self.path.read_bytes()
        costs = analysis_input()["costs"].copy(); costs["fuel"] = 1e308
        with self.assertRaises(ValidationError): self.service.create(analysis_input(period="11/2026", distance_km=5e-324, costs=costs))
        self.assertEqual(self.path.read_bytes(), before); self.assertEqual(self.service.get(existing["id"]), existing)
    def test_invalid_derived_update_preserves_record(self):
        existing = self.service.create(analysis_input()); before = self.path.read_bytes()
        costs = analysis_input()["costs"].copy(); costs["fuel"] = 1e308
        with self.assertRaises(ValidationError): self.service.update(existing["id"], analysis_input(distance_km=5e-324, costs=costs))
        self.assertEqual(self.path.read_bytes(), before); self.assertEqual(self.service.get(existing["id"]), existing)


if __name__ == "__main__": unittest.main()
