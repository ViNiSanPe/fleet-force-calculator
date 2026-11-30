"""Business rules and persistent CRUD operations for fleet analyses."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timezone
from uuid import uuid4

from src.calculations import calculate_indicators
from src.exceptions import AnalysisNotFoundError, DuplicateAnalysisError
from src.storage import JSONStorage
from src.validation import normalize_fleet_name, validate_analysis_input, validate_records


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


class AnalysisService:
    def __init__(self, storage: JSONStorage) -> None:
        self.storage = storage

    @staticmethod
    def _assert_unique(
        records: list[dict[str, object]], candidate: Mapping[str, object], excluded_id: str | None = None
    ) -> None:
        pair = (normalize_fleet_name(candidate["fleet_name"]), candidate["period"])
        for record in records:
            current = (normalize_fleet_name(record["fleet_name"]), record["period"])
            if record["id"] != excluded_id and current == pair:
                raise DuplicateAnalysisError("Já existe uma análise para esta frota e período.")

    def create(self, data: Mapping[str, object]) -> dict[str, object]:
        source = validate_analysis_input(data)
        records = self.storage.load()
        self._assert_unique(records, source)
        timestamp = utc_now()
        record = {
            "id": str(uuid4()),
            **source,
            "created_at": timestamp,
            "updated_at": timestamp,
        }
        resulting = validate_records([*records, record])
        self.storage.save(resulting)
        return record

    def list_all(self) -> list[dict[str, object]]:
        return sorted(
            self.storage.load(),
            key=lambda item: (normalize_fleet_name(item["fleet_name"]), item["period"]),
        )

    def get(self, analysis_id: str) -> dict[str, object]:
        for record in self.storage.load():
            if record["id"] == analysis_id:
                return record
        raise AnalysisNotFoundError("Análise não encontrada.")

    def get_with_indicators(self, analysis_id: str) -> dict[str, object]:
        record = self.get(analysis_id)
        return {**record, "indicators": calculate_indicators(record)}

    def update(self, analysis_id: str, data: Mapping[str, object]) -> dict[str, object]:
        source = validate_analysis_input(data)
        records = self.storage.load()
        index = next((index for index, item in enumerate(records) if item["id"] == analysis_id), None)
        if index is None:
            raise AnalysisNotFoundError("Análise não encontrada.")
        self._assert_unique(records, source, excluded_id=analysis_id)
        previous = records[index]
        updated = {
            "id": previous["id"],
            **source,
            "created_at": previous["created_at"],
            "updated_at": utc_now(),
        }
        records[index] = updated
        self.storage.save(validate_records(records))
        return updated

    def delete(self, analysis_id: str) -> dict[str, object]:
        records = self.storage.load()
        index = next((index for index, item in enumerate(records) if item["id"] == analysis_id), None)
        if index is None:
            raise AnalysisNotFoundError("Análise não encontrada.")
        deleted = records.pop(index)
        self.storage.save(records)
        return deleted
