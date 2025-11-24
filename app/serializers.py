import json
from dataclasses import asdict, is_dataclass
from datetime import date
from typing import Any

from app.models import CostBreakdown, DayPlan, Stop, TripRequest


def _convert(obj: Any):
    if is_dataclass(obj):
        return {k: _convert(v) for k, v in asdict(obj).items()}
    if isinstance(obj, date):
        return obj.isoformat()
    if isinstance(obj, list):
        return [_convert(v) for v in obj]
    if isinstance(obj, dict):
        return {k: _convert(v) for k, v in obj.items()}
    return obj


def itinerary_to_dict(trip: TripRequest, stops: list[Stop], days: list[DayPlan], costs: CostBreakdown | None):
    return {
        "trip": _convert(trip),
        "stops": [_convert(s) for s in stops],
        "days": [_convert(d) for d in days],
        "costs": _convert(costs) if costs else None,
    }


def itinerary_to_json(trip: TripRequest, stops: list[Stop], days: list[DayPlan], costs: CostBreakdown | None) -> str:
    return json.dumps(itinerary_to_dict(trip, stops, days, costs), ensure_ascii=False, indent=2)
