"""Deterministic financial calculations used by every application layer."""

from __future__ import annotations

import math
from collections.abc import Mapping


def _finite_number(value: float | int, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} must be numeric.")
    try:
        number = float(value)
    except OverflowError as exc:
        raise ValueError(f"{field} must be finite.") from exc
    if not math.isfinite(number):
        raise ValueError(f"{field} must be finite.")
    return number


def calculate_total_cost(costs: Mapping[str, float]) -> float:
    try:
        total = math.fsum(_finite_number(value, "cost") for value in costs.values())
    except OverflowError as exc:
        raise ValueError("The total cost is not finite.") from exc
    if not math.isfinite(total):
        raise ValueError("The total cost is not finite.")
    return total


def calculate_average_cost_per_vehicle(total_cost: float, vehicle_count: int) -> float:
    total = _finite_number(total_cost, "total_cost")
    if isinstance(vehicle_count, bool) or not isinstance(vehicle_count, int) or vehicle_count <= 0:
        raise ValueError("Vehicle count must be a positive integer.")
    result = total / vehicle_count
    if not math.isfinite(result):
        raise ValueError("The average cost per vehicle is not finite.")
    return result


def calculate_cost_per_km(total_cost: float, distance_km: float) -> float | None:
    total = _finite_number(total_cost, "total_cost")
    distance = _finite_number(distance_km, "distance_km")
    if distance < 0:
        raise ValueError("Distance cannot be negative.")
    if distance == 0:
        return None
    result = total / distance
    if not math.isfinite(result):
        raise ValueError("The cost per kilometer is not finite.")
    return result


def calculate_cost_distribution(
    costs: Mapping[str, float], total_cost: float
) -> dict[str, float | None]:
    total = _finite_number(total_cost, "total_cost")
    if total < 0:
        raise ValueError("Total cost cannot be negative.")
    validated = {key: _finite_number(value, "cost") for key, value in costs.items()}
    if total == 0:
        return {category: None for category in validated}
    return {category: cost / total * 100 for category, cost in validated.items()}


def find_highest_cost_category(costs: Mapping[str, float]) -> tuple[str, float] | None:
    validated = {key: _finite_number(value, "cost") for key, value in costs.items()}
    if not validated or all(cost == 0 for cost in validated.values()):
        return None
    return max(validated.items(), key=lambda item: item[1])


def calculate_average_consumption(distance_km: float, liters: float) -> float | None:
    distance = _finite_number(distance_km, "distance_km")
    fuel = _finite_number(liters, "fuel_consumption_liters")
    if distance < 0 or fuel < 0:
        raise ValueError("Distance and fuel consumption cannot be negative.")
    if fuel == 0:
        return None
    result = distance / fuel
    if not math.isfinite(result):
        raise ValueError("The average fuel consumption is not finite.")
    return result


def calculate_fuel_cost_per_km(fuel_cost: float, distance_km: float) -> float | None:
    cost = _finite_number(fuel_cost, "fuel_cost")
    distance = _finite_number(distance_km, "distance_km")
    if cost < 0 or distance < 0:
        raise ValueError("Fuel cost and distance cannot be negative.")
    if distance == 0:
        return None
    result = cost / distance
    if not math.isfinite(result):
        raise ValueError("The fuel cost per kilometer is not finite.")
    return result


def calculate_indicators(analysis: Mapping[str, object]) -> dict[str, object]:
    """Calculate all derived indicators without mutating the source record."""
    costs = analysis["costs"]
    if not isinstance(costs, Mapping):
        raise ValueError("Costs must be a mapping.")
    total = calculate_total_cost(costs) 
    distance = analysis["distance_km"]
    liters = analysis["fuel_consumption_liters"]
    vehicles = analysis["vehicle_count"]
    return {
        "total_cost": total,
        "average_cost_per_vehicle": calculate_average_cost_per_vehicle(total, vehicles), 
        "cost_per_km": calculate_cost_per_km(total, distance), 
        "cost_distribution": calculate_cost_distribution(costs, total), 
        "highest_cost_category": find_highest_cost_category(costs), 
        "average_fuel_consumption": calculate_average_consumption(distance, liters), 
        "fuel_cost_per_km": calculate_fuel_cost_per_km(costs["fuel"], distance), 
    }
