"""Validated JSON persistence with atomic replacement."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from src.exceptions import CorruptedStorageError, FleetForceError, StorageError
from src.validation import SCHEMA_VERSION, validate_records

DEFAULT_STORAGE_PATH = Path(__file__).resolve().parent.parent / "data" / "analyses.json"


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"Non-standard JSON constant: {value}")


class JSONStorage:
    """Store source analysis records in a versioned local JSON document."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path is not None else DEFAULT_STORAGE_PATH

    def initialize(self) -> None:
        if not self.path.exists():
            self.save([])
        else:
            self.load()

    def load(self) -> list[dict[str, object]]:
        if not self.path.exists():
            return []
        try:
            with self.path.open("r", encoding="utf-8") as file:
                document = json.load(file, parse_constant=_reject_json_constant)
        except FileNotFoundError:
            return []
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
            raise CorruptedStorageError(
                "O arquivo de dados está corrompido e foi preservado sem alterações."
            ) from exc
        except (PermissionError, OSError) as exc:
            raise StorageError(f"Não foi possível ler o arquivo de dados: {exc}") from exc

        try:
            if not isinstance(document, dict) or set(document) != {"schema_version", "analyses"}:
                raise ValueError("invalid root structure")
            if isinstance(document["schema_version"], bool) or document["schema_version"] != SCHEMA_VERSION:
                raise ValueError("unsupported schema version")
            if not isinstance(document["analyses"], list):
                raise ValueError("analyses is not a list")
            return validate_records(document["analyses"])
        except (FleetForceError, TypeError, ValueError, KeyError) as exc:
            raise CorruptedStorageError(
                "O arquivo de dados possui estrutura inválida ou versão incompatível e foi preservado."
            ) from exc

    def save(self, records: list[dict[str, object]]) -> None:
        validated = validate_records(records)
        document: dict[str, Any] = {
            "schema_version": SCHEMA_VERSION,
            "analyses": validated,
        }
        temporary_path: Path | None = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.path.parent,
                prefix=f".{self.path.name}.",
                suffix=".tmp",
                delete=False,
            ) as file:
                temporary_path = Path(file.name)
                json.dump(document, file, ensure_ascii=False, indent=2, allow_nan=False)
                file.write("\n")
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary_path, self.path)
            temporary_path = None
        except (PermissionError, OSError, TypeError, ValueError) as exc:
            raise StorageError(f"Não foi possível salvar os dados com segurança: {exc}") from exc
        finally:
            if temporary_path is not None:
                try:
                    temporary_path.unlink(missing_ok=True)
                except OSError:
                    pass
