import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.exceptions import CorruptedStorageError, StorageError
from src.storage import JSONStorage
from tests.helpers import record


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.path = Path(self.temp.name) / "nested" / "analyses.json"; self.storage = JSONStorage(self.path)
    def tearDown(self): self.temp.cleanup()
    def test_missing_file_is_empty(self): self.assertEqual(self.storage.load(), [])
    def test_initialize_creates_formatted_file_and_directory(self):
        self.storage.initialize(); self.assertTrue(self.path.exists()); self.assertEqual(json.loads(self.path.read_text(encoding="utf-8"))["analyses"], [])
    def test_successful_persistence_and_recovery(self):
        item = record(); self.storage.save([item]); self.assertEqual(JSONStorage(self.path).load(), [item])
    def test_multiple_records(self):
        items = [record(), record(period="2026-11")]; self.storage.save(items); self.assertEqual(len(self.storage.load()), 2)
    def test_corrupted_json_is_preserved(self):
        self.path.parent.mkdir(); self.path.write_text("{broken", encoding="utf-8")
        with self.assertRaises(CorruptedStorageError): self.storage.load()
        self.assertEqual(self.path.read_text(encoding="utf-8"), "{broken")
    def test_nonstandard_json_number_rejected(self):
        self.path.parent.mkdir(); self.path.write_text('{"schema_version":1,"analyses":[NaN]}', encoding="utf-8")
        with self.assertRaises(CorruptedStorageError): self.storage.load()
    def test_recovery_rejects_non_finite_derived_indicator(self):
        item = record(distance_km=5e-324); item["costs"]["fuel"] = 1e308
        self.path.parent.mkdir(); self.path.write_text(json.dumps({"schema_version": 1, "analyses": [item]}), encoding="utf-8")
        before = self.path.read_bytes()
        with self.assertRaises(CorruptedStorageError): self.storage.load()
        self.assertEqual(self.path.read_bytes(), before)
    def test_invalid_root_structure(self):
        self.path.parent.mkdir(); self.path.write_text("[]", encoding="utf-8")
        with self.assertRaises(CorruptedStorageError): self.storage.load()
    def test_unsupported_schema(self):
        self.path.parent.mkdir(); self.path.write_text('{"schema_version":2,"analyses":[]}', encoding="utf-8")
        with self.assertRaises(CorruptedStorageError): self.storage.load()
    def test_boolean_schema_is_not_version_one(self):
        self.path.parent.mkdir(); self.path.write_text('{"schema_version":true,"analyses":[]}', encoding="utf-8")
        with self.assertRaises(CorruptedStorageError): self.storage.load()
    def test_read_failure_is_storage_error(self):
        self.storage.initialize()
        with patch("pathlib.Path.open", side_effect=PermissionError("blocked")), self.assertRaises(StorageError): self.storage.load()
    def test_replace_failure_preserves_existing_data(self):
        original = record(); self.storage.save([original]); before = self.path.read_bytes()
        with patch("src.storage.os.replace", side_effect=OSError("failed")), self.assertRaises(StorageError):
            self.storage.save([original, record(period="2026-11")])
        self.assertEqual(self.path.read_bytes(), before)
    def test_temporary_file_is_cleaned_after_failure(self):
        self.storage.save([record()])
        with patch("src.storage.os.replace", side_effect=OSError("failed")), self.assertRaises(StorageError): self.storage.save([record()])
        self.assertEqual(list(self.path.parent.glob("*.tmp")), [])
    def test_write_failure_is_storage_error(self):
        with patch("src.storage.tempfile.NamedTemporaryFile", side_effect=PermissionError("blocked")), self.assertRaises(StorageError): self.storage.save([])


if __name__ == "__main__": unittest.main()
