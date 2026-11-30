"""Terminal data collection helpers; business validation remains centralized."""

from __future__ import annotations

import math
from collections.abc import Mapping

from src.exceptions import OperationCancelled, ValidationError
from src.validation import COST_CATEGORIES, normalize_period, validate_analysis_input

COST_LABELS = {
    "fuel": "Combustível",
    "maintenance": "Manutenção",
    "tolls": "Pedágios",
    "fines": "Multas",
    "taxes": "Impostos",
    "other": "Outros custos",
}


def read_nonnegative_float(message: str, default: float | None = None) -> float:
    while True:
        raw = input(message).strip().replace(",", ".")
        if not raw and default is not None:
            return default
        try:
            value = float(raw)
            if value < 0 or not math.isfinite(value):
                raise ValueError
            return value
        except ValueError:
            print("Valor inválido. Informe um número finito maior ou igual a zero.")


def read_positive_int(message: str, default: int | None = None) -> int:
    while True:
        raw = input(message).strip()
        if not raw and default is not None:
            return default
        try:
            value = int(raw)
            if value > 0:
                return value
        except ValueError:
            pass
        print("Valor inválido. Informe um número inteiro maior que zero.")


def read_required_text(message: str, default: str | None = None) -> str:
    while True:
        value = input(message).strip()
        if value:
            return value
        if default is not None:
            return default
        print("Este campo é obrigatório.")


def read_period(message: str, default: str | None = None) -> str:
    while True:
        raw_default = None
        if default:
            year, month = default.split("-")
            raw_default = f"{month}/{year}"
        value = read_required_text(message, raw_default)
        try:
            return normalize_period(value)
        except ValidationError as exc:
            print(exc)


def collect_fleet_data(existing: Mapping[str, object] | None = None) -> dict[str, object]:
    """Collect a complete create/update payload; blank fields preserve update values."""
    editing = existing is not None
    suffix = " (Enter mantém o valor atual)" if editing else ""
    print("\n=== DADOS DA ANÁLISE ===")
    fleet_name = read_required_text(
        f"Nome da frota{suffix} (0 para cancelar): ", existing["fleet_name"] if existing else None 
    )
    if fleet_name == "0":
        raise OperationCancelled("Operação cancelada. Nenhum dado foi alterado.")
    period = read_period(
        f"Período MM/AAAA{suffix}: ", existing["period"] if existing else None 
    )
    vehicle_count = read_positive_int(
        f"Quantidade de veículos{suffix}: ", existing["vehicle_count"] if existing else None 
    )
    distance = read_nonnegative_float(
        f"Quilômetros percorridos{suffix}: ", existing["distance_km"] if existing else None 
    )
    liters = read_nonnegative_float(
        f"Combustível consumido em litros{suffix}: ",
        existing["fuel_consumption_liters"] if existing else None, 
    )
    previous_costs = existing["costs"] if existing else {}
    if not isinstance(previous_costs, Mapping):
        previous_costs = {}
    costs = {}
    for category in COST_CATEGORIES:
        default = previous_costs.get(category) if editing else None
        costs[category] = read_nonnegative_float(
            f"Gasto com {COST_LABELS[category].lower()}{suffix} (R$): ", default 
        )
    return validate_analysis_input({
        "fleet_name": fleet_name,
        "period": period,
        "vehicle_count": vehicle_count,
        "distance_km": distance,
        "fuel_consumption_liters": liters,
        "costs": costs,
    })
