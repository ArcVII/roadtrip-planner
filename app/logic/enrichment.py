from datetime import date
from typing import Optional

from app.apis.pois import get_pois_near
from app.exceptions import POIError
from app.models import DayPlan, Poi, RouteSegment, Stop
from app.utils.logger import debug


# Add POIs, local food tips, and seasonal notes
def detour_radius_km(exploration_level: float) -> float:
    """Allow more off-route detours for exploratory trips (10–40 km)."""
    return 10.0 + 30.0 * exploration_level


def pois_per_day(exploration_level: float) -> int:
    """Return 1–4 POIs per day depending on exploration level."""
    return int(1 + round(3 * exploration_level))


def build_day_plan(
    day_index: int,
    day_type: str,
    date: Optional[date],
    from_stop: Stop,
    to_stop: Stop,
    segment: Optional[RouteSegment],
    month: Optional[int],
    exploration_level: float,
    country_food_db,
    climate_db,
    poi_kinds: str = "interesting_places",
) -> DayPlan:
    radius_km = detour_radius_km(exploration_level)
    num_pois = pois_per_day(exploration_level)
    radius_m = int(radius_km * 1000)

    climate_note = climate_note_for(to_stop, month, climate_db) if month else "Climate data unavailable"
    food_suggestions = food_suggestions_for(to_stop, country_food_db)

    pois: list[Poi] = []
    if day_type == "drive":
        mid_coord = None
        if segment and segment.polyline:
            mid_coord = segment.polyline[len(segment.polyline) // 2]
        elif segment:
            mid_coord = segment.start
        try:
            if mid_coord:
                pois.extend(get_pois_near(mid_coord, kinds=poi_kinds, radius_m=radius_m, limit=num_pois))
            pois.extend(get_pois_near(to_stop.coord, kinds=poi_kinds, radius_m=radius_m, limit=num_pois))
        except POIError as exc:
            debug("poi fetch failed", exc)
    else:
        try:
            pois.extend(get_pois_near(to_stop.coord, kinds=poi_kinds, radius_m=radius_m, limit=num_pois))
        except POIError as exc:
            debug("poi fetch failed", exc)

    # Deduplicate POIs by name
    seen = set()
    deduped: list[Poi] = []
    for poi in pois:
        if poi.name in seen:
            continue
        seen.add(poi.name)
        deduped.append(poi)

    if day_type == "rest":
        route_description = f"Rest day in {to_stop.name}: explore locally."
        distance_km = 0.0
        drive_time_hours = 0.0
        notes = [climate_note, "Local exploration day"]
    elif day_type == "drive_local":
        route_description = f"Short local driving and exploration around {to_stop.name}."
        distance_km = segment.distance_km * 0.2 if segment else 0.0
        drive_time_hours = segment.duration_hours * 0.2 if segment else 0.5
        notes = [climate_note, f"Local drive within ~{radius_km:.0f} km"]
    else:
        distance_km = segment.distance_km if segment else 0.0
        drive_time_hours = segment.duration_hours if segment else 0.0
        route_description = segment.route_description if hasattr(segment, "route_description") else f"Drive from {from_stop.name} to {to_stop.name}"
        notes = [climate_note, f"Target POIs: {num_pois}, within {radius_km:.0f} km radius"]

    if not route_description:
        route_description = f"Travel between {from_stop.name} and {to_stop.name}"

    if not deduped:
        notes.append("POIs unavailable or not found for this leg.")

    return DayPlan(
        day_index=day_index,
        date=date,
        from_stop=from_stop,
        to_stop=to_stop,
        distance_km=distance_km,
        drive_time_hours=drive_time_hours,
        route_description=route_description,
        poi_stops=deduped[:num_pois],
        food_suggestions=food_suggestions,
        lodging_suggestion="",
        notes=notes,
    )


def climate_note_for(stop: Stop, month: int, climate_baselines: dict) -> str:
    country_data = climate_baselines.get(stop.country.upper(), {}) if climate_baselines else {}
    month_data = country_data.get(month, {})
    if not month_data:
        return "Climate: data not available"
    temp = month_data.get("avg_temp_c")
    daylight = month_data.get("daylight_hours")
    rain = month_data.get("rain_chance", "unknown")
    parts = []
    if temp is not None:
        parts.append(f"~{temp}C")
    if daylight is not None:
        parts.append(f"{daylight}h daylight")
    parts.append(f"rain {rain}")
    return f"Climate: {'; '.join(parts)}"


def food_suggestions_for(stop: Stop, foods: dict) -> list[str]:
    country_data = foods.get(stop.country.upper(), {}) if foods else {}
    suggestions = []
    general = country_data.get("general") or []
    city_specific = country_data.get(stop.name) or []
    suggestions.extend(general[:2])
    if city_specific:
        suggestions.extend(city_specific[:1])
    if not suggestions:
        suggestions.append("Local food tips unavailable; explore popular spots nearby.")
    return suggestions
