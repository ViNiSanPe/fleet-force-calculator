"""Brazilian Portuguese terminal reports and locale-independent formatting."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from src.calculations import calculate_indicators
from src.input import COST_LABELS
from src.validation import COST_CATEGORIES

UNAVAILABLE = "Indisponível"


def format_number(value: float | int, decimals: int = 2) -> str:
    return f"{value:,.{decimals}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def format_currency(value: float | int) -> str:
    return f"R$ {format_number(value)}"


def format_period(period: str) -> str:
    year, month = period.split("-")
    return f"{month}/{year}"


def _optional_currency(value: object, reason: str) -> str:
    return f"{UNAVAILABLE} ({reason})" if value is None else format_currency(value) 


def _optional_number(value: object, unit: str, reason: str) -> str:
    return f"{UNAVAILABLE} ({reason})" if value is None else f"{format_number(value)} {unit}" 


def build_report(data: Mapping[str, object]) -> str:
    indicators = calculate_indicators(data)
    costs = data["costs"]
    distribution = indicators["cost_distribution"]
    if not isinstance(costs, Mapping) or not isinstance(distribution, Mapping):
        raise ValueError("Invalid report data.")
    lines = [
        "=" * 64,
        "                 FLEET FORCE | RELATÓRIO",
        "=" * 64,
        f"Frota: {data['fleet_name']}",
        f"Período: {format_period(data['period'])}", 
        f"Veículos: {data['vehicle_count']}",
        f"Distância percorrida: {format_number(data['distance_km'])} km", 
        f"Combustível consumido: {format_number(data['fuel_consumption_liters'])} L", 
        "",
        "CUSTOS POR CATEGORIA",
        "-" * 64,
    ]
    for category in COST_CATEGORIES:
        percentage = distribution[category]
        share = f"{UNAVAILABLE} (custo total zero)" if percentage is None else f"{format_number(percentage)}%" 
        lines.append(f"{COST_LABELS[category]:<20} {format_currency(costs[category]):>20}  {share:>18}") 
    lines.extend([
        "",
        "INDICADORES",
        "-" * 64,
        f"Custo total: {format_currency(indicators['total_cost'])}", 
        f"Custo médio por veículo: {format_currency(indicators['average_cost_per_vehicle'])}", 
        f"Custo por quilômetro: {_optional_currency(indicators['cost_per_km'], '0 km informado')}{'' if indicators['cost_per_km'] is None else '/km'}",
    ])
    highest = indicators["highest_cost_category"]
    if highest is None:
        lines.append("Maior categoria de despesa: nenhuma (todos os custos são zero)")
    else:
        category, value = highest 
        share = distribution[category]
        lines.append(
            f"Maior categoria de despesa: {COST_LABELS[category]} "
            f"({format_currency(value)}, {format_number(share)}%)"
        )
    lines.append(
        "Consumo médio: " + _optional_number(
            indicators["average_fuel_consumption"], "km/L", "0 litro informado"
        )
    )
    fuel_per_km = indicators["fuel_cost_per_km"]
    lines.append(
        f"Custo de combustível por km: {_optional_currency(fuel_per_km, '0 km informado')}"
        f"{'' if fuel_per_km is None else '/km'}"
    )
    lines.append("=" * 64)
    return "\n".join(lines)


def build_history_report(records: Sequence[Mapping[str, object]]) -> str:
    if not records:
        return "Nenhuma análise cadastrada no histórico."
    lines = ["HISTÓRICO DE ANÁLISES", "-" * 78]
    current_fleet = None
    for index, record in enumerate(records, start=1):
        if record["fleet_name"] != current_fleet:
            current_fleet = record["fleet_name"]
            lines.append(f"\n{current_fleet}")
        total = calculate_indicators(record)["total_cost"]
        lines.append(
            f"[{index}] {format_period(record['period'])} | " 
            f"{record['vehicle_count']} veículos | {format_currency(total)}" 
        )
    return "\n".join(lines)


METRIC_LABELS = {
    "total_cost": "Custo total", "average_cost_per_vehicle": "Custo por veículo",
    "cost_per_km": "Custo por km", "fuel": "Combustível", "maintenance": "Manutenção",
    "tolls": "Pedágios", "fines": "Multas", "taxes": "Impostos", "other": "Outros",
    "vehicle_count": "Quantidade de veículos", "distance_km": "Distância percorrida",
    "average_fuel_consumption": "Consumo médio", "fuel_cost_per_km": "Combustível por km",
}
NON_CURRENCY = {"vehicle_count", "distance_km", "average_fuel_consumption"}


def build_comparison_report(comparison: Mapping[str, object]) -> str:
    metrics = comparison["metrics"]
    if not isinstance(metrics, Mapping):
        raise ValueError("Invalid comparison data.")
    lines = [
        "=" * 96, "FLEET FORCE | COMPARAÇÃO HISTÓRICA", "=" * 96,
        f"Frota: {comparison['fleet_name']}",
        f"Período anterior: {format_period(comparison['previous_period'])}", 
        f"Período atual: {format_period(comparison['current_period'])}", 
        "", f"{'Indicador':<26} {'Anterior':>16} {'Atual':>16} {'Variação':>16} {'Variação %':>16}  Tendência",
        "-" * 112,
    ]
    for key, label in METRIC_LABELS.items():
        item = metrics[key]
        if not isinstance(item, Mapping):
            continue
        formatter = format_number if key in NON_CURRENCY else format_currency
        previous = UNAVAILABLE if item["previous"] is None else formatter(item["previous"]) 
        current = UNAVAILABLE if item["current"] is None else formatter(item["current"]) 
        absolute = UNAVAILABLE if item["absolute"] is None else formatter(item["absolute"]) 
        if item["percentage"] is not None:
            percentage = f"{format_number(item['percentage'])}%"
        elif item["previous"] is None or item["current"] is None:
            percentage = "Indisponível (indicador não disponível)"
        else:
            percentage = "Indisponível (base zero)"
        lines.append(f"{label:<26} {previous:>16} {current:>16} {absolute:>16} {percentage:>24}  {item['trend']}")
    lines.extend(["=" * 112, "Observação: variações financeiras devem ser interpretadas com o contexto operacional exibido."])
    return "\n".join(lines)
