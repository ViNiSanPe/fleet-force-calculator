from uuid import uuid4


def analysis_input(**changes):
    data = {
        "fleet_name": "Frota Comercial", "period": "10/2026", "vehicle_count": 40,
        "distance_km": 85000.0, "fuel_consumption_liters": 9500.0,
        "costs": {"fuel": 54000.0, "maintenance": 18000.0, "tolls": 12000.0,
                  "fines": 3000.0, "taxes": 8000.0, "other": 2000.0},
    }
    data.update(changes)
    return data


def record(**changes):
    data = analysis_input()
    data["period"] = "2026-10"
    data.update({"id": str(uuid4()), "created_at": "2026-11-27T05:00:00Z", "updated_at": "2026-11-27T05:00:00Z"})
    data.update(changes)
    return data
