# Domain models for routes, days, and stops
from dataclasses import dataclass, field
from typing import List, Optional, Literal
from datetime import date


TripType = Literal["one_way", "round_trip"]


@dataclass
class TripRequest:
    origin: str
    destination: str
    start_date: Optional[date]          # or month/season string if date not known
    total_days: int
    travelers: int
    trip_type: TripType
    exploration_level: float            # 0.0 direct, 1.0 exploratory
    month: Optional[int] = None         # 1-12 if provided via CLI
    # later: interests, max_daily_drive_hours, budget_level...


@dataclass
class Coordinate:
    lat: float
    lon: float


@dataclass
class RouteSegment:
    start: Coordinate
    end: Coordinate
    distance_km: float
    duration_hours: float
    polyline: List[Coordinate] = field(default_factory=list)
    route_description: str = ""


@dataclass
class Stop:
    name: str            # city/town name
    country: str
    coord: Coordinate
    is_origin: bool = False
    is_destination: bool = False


@dataclass
class Poi:
    name: str
    kind: str
    coord: Coordinate
    short_desc: Optional[str] = None


@dataclass
class DayPlan:
    day_index: int
    date: Optional[date]
    from_stop: Stop
    to_stop: Stop
    distance_km: float
    drive_time_hours: float
    route_description: str
    poi_stops: List[Poi]
    food_suggestions: List[str]
    lodging_suggestion: str
    notes: List[str]


@dataclass
class CostBreakdown:
    total_distance_km: float
    fuel_eur: float
    lodging_eur: float
    meals_eur: float
    activities_eur: float
    total_eur_min: float
    total_eur_max: float
