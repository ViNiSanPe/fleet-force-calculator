"""Central validation for interactive and persisted Fleet Force data."""

from __future__ import annotations

import math
import re
import unicodedata
from collections.abc import Mapping, Sequence
from datetime import datetime
from uuid import UUID

from src.calculations import calculate_indicators
from src.exceptions import DuplicateAnalysisError, ValidationError

SCHEMA_VERSION = 1
COST_CATEGORIES = ("fuel", "maintenance", "tolls", "fines", "taxes", "other")
RECORD_FIELDS = {
    "id", "fleet_name", "period", "vehicle_count", "distance_km",
    "fuel_consumption_liters", "costs", "created_at", "updated_at",
}


def normalize_fleet_name(name: str) -> str:
    if not isinstance(name, str) or not name.strip():
        raise ValidationError("O nome da frota é obrigatório.")
    compact = " ".join(name.split())
    decomposed = unicodedata.normalize("NFKD", compact)
    return "".join(char for char in decomposed if not unicodedata.combining(char)).casefold()


def normalize_period(period: str) -> str:
    if not isinstance(period, str):
        raise ValidationError("O período deve ser informado como MM/AAAA.")
    value = period.strip()
    match = re.fullmatch(r"(\d{2})/(\d{4})", value)
    if match:
        month, year = int(match.group(1)), int(match.group(2))
    else:
        match = re.fullmatch(r"(\d{4})-(\d{2})", value)
        if not match:
            raise ValidationError("Período inválido. Use MM/AAAA.")
        year, month = int(match.group(1)), int(match.group(2))
    if not 1 <= month <= 12 or year < 1:
        raise ValidationError("Período inválido. Informe um mês e ano reais.")
    return f"{year:04d}-{month:02d}"


def _number(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{label} deve ser um número.")
    try:
        number = float(value)
    except OverflowError as exc:
        raise ValidationError(f"{label} deve ser finito.") from exc
    if not math.isfinite(number):
        raise ValidationError(f"{label} deve ser finito.")
    if number < 0:
        raise ValidationError(f"{label} não pode ser negativo.")
    return number


def validate_derived_indicators(data: Mapping[str, object]) -> dict[str, object]:
    """Reject source data when a calculated indicator is invalid or non-finite."""
    try:
        indicators = calculate_indicators(data)
    except (ValueError, OverflowError, ZeroDivisionError) as exc:
        raise ValidationError(
            "Os dados produzem indicadores derivados inválidos ou não finitos."
        ) from exc

    def ensure_finite(value: object) -> None:
        if isinstance(value, Mapping):
            for nested in value.values():
                ensure_finite(nested)
        elif isinstance(value, (list, tuple)):
            for nested in value:
                ensure_finite(nested)
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            try:
                finite = math.isfinite(value)
            except OverflowError as exc:
                raise ValidationError("Um indicador calculado excede o limite numérico.") from exc
            if not finite:
                raise ValidationError("Um indicador calculado não é finito.")

    ensure_finite(indicators)
    return indicators


def _timestamp(value: object, label: str) -> str:
    if not isinstance(value, str):
        raise ValidationError(f"{label} inválido.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValidationError(f"{label} inválido.") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValidationError(f"{label} deve possuir fuso horário.")
    return value


def validate_analysis_input(data: Mapping[str, object]) -> dict[str, object]:
    required = {"fleet_name", "period", "vehicle_count", "distance_km", "fuel_consumption_liters", "costs"}
    missing = required - set(data)
    if missing:
        raise ValidationError(f"Campos obrigatórios ausentes: {', '.join(sorted(missing))}.")
    unexpected = set(data) - required
    if unexpected:
        raise ValidationError(f"Campos inesperados: {', '.join(sorted(unexpected))}.")
    name = data["fleet_name"]
    normalize_fleet_name(name)  
    vehicles = data["vehicle_count"]
    if isinstance(vehicles, bool) or not isinstance(vehicles, int) or vehicles <= 0:
        raise ValidationError("A quantidade de veículos deve ser um inteiro maior que zero.")
    try:
        finite_vehicle_count = math.isfinite(float(vehicles))
    except OverflowError as exc:
        raise ValidationError("A quantidade de veículos excede o limite numérico.") from exc
    if not finite_vehicle_count:
        raise ValidationError("A quantidade de veículos excede o limite numérico.")
    costs = data["costs"]
    if not isinstance(costs, Mapping):
        raise ValidationError("Os custos devem ser informados por categoria.")
    keys = set(costs)
    expected = set(COST_CATEGORIES)
    if keys != expected:
        missing_costs = expected - keys
        extra_costs = keys - expected
        details = []
        if missing_costs:
            details.append("ausentes: " + ", ".join(sorted(missing_costs)))
        if extra_costs:
            details.append("inesperadas: " + ", ".join(sorted(extra_costs)))
        raise ValidationError("Categorias de custo inválidas (" + "; ".join(details) + ").")
    validated_costs = {category: _number(costs[category], f"Custo {category}") for category in COST_CATEGORIES}
    validated = {
        "fleet_name": " ".join(name.split()),  
        "period": normalize_period(data["period"]),  
        "vehicle_count": vehicles,
        "distance_km": _number(data["distance_km"], "Distância"),
        "fuel_consumption_liters": _number(data["fuel_consumption_liters"], "Consumo de combustível"),
        "costs": validated_costs,
    }
    validate_derived_indicators(validated)
    return validated


def validate_record(record: Mapping[str, object]) -> dict[str, object]:
    if set(record) != RECORD_FIELDS:
        missing = RECORD_FIELDS - set(record)
        extra = set(record) - RECORD_FIELDS
        detail = []
        if missing:
            detail.append("ausentes: " + ", ".join(sorted(missing)))
        if extra:
            detail.append("inesperados: " + ", ".join(sorted(extra)))
        raise ValidationError("Estrutura de análise inválida (" + "; ".join(detail) + ").")
    identifier = record["id"]
    if not isinstance(identifier, str):
        raise ValidationError("Identificador inválido.")
    try:
        UUID(identifier)
    except ValueError as exc:
        raise ValidationError("Identificador inválido.") from exc
    source = {key: record[key] for key in (
        "fleet_name", "period", "vehicle_count", "distance_km", "fuel_consumption_liters", "costs"
    )}
    validated = validate_analysis_input(source)
    created = _timestamp(record["created_at"], "Data de criação")
    updated = _timestamp(record["updated_at"], "Data de atualização")
    if datetime.fromisoformat(updated.replace("Z", "+00:00")) < datetime.fromisoformat(created.replace("Z", "+00:00")):
        raise ValidationError("A atualização não pode ser anterior à criação.")
    return {"id": identifier, **validated, "created_at": created, "updated_at": updated}


def validate_records(records: Sequence[Mapping[str, object]]) -> list[dict[str, object]]:
    if isinstance(records, (str, bytes)) or not isinstance(records, Sequence):
        raise ValidationError("A coleção de análises deve ser uma lista.")
    validated = [validate_record(record) for record in records]
    ids: set[str] = set()
    pairs: set[tuple[str, str]] = set()
    for record in validated:
        identifier = record["id"]
        pair = (normalize_fleet_name(record["fleet_name"]), record["period"])  
        if identifier in ids:
            raise DuplicateAnalysisError("Há identificadores de análise duplicados.")
        if pair in pairs:
            raise DuplicateAnalysisError("Há mais de uma análise para a mesma frota e período.")
        ids.add(identifier)  
        pairs.add(pair)  
    return validated
