"""Historical comparison calculations for two periods of the same fleet."""

from __future__ import annotations

import math
from collections.abc import Mapping

from src.calculations import calculate_indicators
from src.exceptions import ValidationError
from src.validation import normalize_fleet_name, validate_record

COMPARISON_TOLERANCE = 0.005


def compare_values(previous: float | None, current: float | None) -> dict[str, float | str | None]:
    if previous is None or current is None:
        return {"previous": previous, "current": current, "absolute": None, "percentage": None, "trend": "Não comparável"}
    try:
        difference = current - previous
    except OverflowError as exc:
        raise ValidationError("A variação absoluta calculada excede o limite numérico.") from exc
    if math.isclose(previous, current, rel_tol=0.0, abs_tol=COMPARISON_TOLERANCE):
        trend = "Estável"
    else:
        trend = "Aumentou" if difference > 0 else "Diminuiu"
    try:
        percentage = None if previous == 0 else difference / previous * 100
    except OverflowError as exc:
        raise ValidationError("A variação percentual calculada excede o limite numérico.") from exc
    if percentage is not None and not math.isfinite(percentage):
        raise ValidationError("A variação percentual calculada não é finita.")
    return {"previous": previous, "current": current, "absolute": difference, "percentage": percentage, "trend": trend}


def compare_analyses(first: Mapping[str, object], second: Mapping[str, object]) -> dict[str, object]:
    first = validate_record(first)
    second = validate_record(second)
    if first["id"] == second["id"]:
        raise ValidationError("Selecione duas análises diferentes.")
    if normalize_fleet_name(first["fleet_name"]) != normalize_fleet_name(second["fleet_name"]):
        raise ValidationError("A comparação exige análises da mesma frota.")
    if first["period"] == second["period"]:
        raise ValidationError("Selecione dois períodos mensais distintos.")
    previous, current = sorted((first, second), key=lambda item: item["period"])
    old = calculate_indicators(previous)
    new = calculate_indicators(current)
    old_costs = previous["costs"]
    new_costs = current["costs"]
    if not isinstance(old_costs, Mapping) or not isinstance(new_costs, Mapping):
        raise ValidationError("Custos inválidos para comparação.")
    metric_values = {
        "total_cost": (old["total_cost"], new["total_cost"]),
        "average_cost_per_vehicle": (old["average_cost_per_vehicle"], new["average_cost_per_vehicle"]),
        "cost_per_km": (old["cost_per_km"], new["cost_per_km"]),
        "fuel": (old_costs["fuel"], new_costs["fuel"]),
        "maintenance": (old_costs["maintenance"], new_costs["maintenance"]),
        "tolls": (old_costs["tolls"], new_costs["tolls"]),
        "fines": (old_costs["fines"], new_costs["fines"]),
        "taxes": (old_costs["taxes"], new_costs["taxes"]),
        "other": (old_costs["other"], new_costs["other"]),
        "vehicle_count": (previous["vehicle_count"], current["vehicle_count"]),
        "distance_km": (previous["distance_km"], current["distance_km"]),
        "average_fuel_consumption": (old["average_fuel_consumption"], new["average_fuel_consumption"]),
        "fuel_cost_per_km": (old["fuel_cost_per_km"], new["fuel_cost_per_km"]),
    }
    metrics = {
        key: compare_values(values[0], values[1])  # type: ignore[arg-type]
        for key, values in metric_values.items()
    }
    return {
        "fleet_name": previous["fleet_name"],
        "previous_period": previous["period"],
        "current_period": current["period"],
        "metrics": metrics,
    }
