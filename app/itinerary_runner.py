from typing import List, Sequence

from app.apis.geocoding import geocode_place, reverse_geocode
from app.apis.routing import get_route
from app.exceptions import GeocodingError, ItineraryBuildError, POIError, RoutingError
from app.data_loader import (
    load_climate_baselines,
    load_cost_baselines,
    load_foods,
    load_fuel_baselines,
)
from app.logic.costing import estimate_costs
from app.logic.enrichment import build_day_plan
from app.logic.segmentation import (
    allocate_day_labels,
    pick_segment_endpoints,
    segment_route_by_days,
    _haversine_km,
)
from app.logic.validation import validate_itinerary
from app.models import Coordinate, DayPlan, RouteSegment, Stop, TripRequest
from app.utils.logger import debug


def _coordinate_at_fraction(coords: List[Coordinate], fraction: float, fallback_start: Coordinate, fallback_end: Coordinate) -> Coordinate:
    if coords:
        idx = min(len(coords) - 1, max(0, int(fraction * (len(coords) - 1))))
        return coords[idx]
    # fallback linear interpolation
    lat = fallback_start.lat + (fallback_end.lat - fallback_start.lat) * fraction
    lon = fallback_start.lon + (fallback_end.lon - fallback_start.lon) * fraction
    return Coordinate(lat=lat, lon=lon)


def _route_description(instructions: Sequence, duration_hours: float) -> str:
    roads = []
    if instructions:
        first_seg = instructions[0]
        steps = first_seg.get("steps", []) if isinstance(first_seg, dict) else []
        for step in steps:
            text = step.get("instruction") if isinstance(step, dict) else None
            if text:
                parts = text.split(" onto ")
                if len(parts) > 1:
                    roads.append(parts[1].split(",")[0])
                elif "onto" in text:
                    roads.append(text.split("onto")[-1].strip())
            if len(roads) >= 3:
                break
    roads = [r for r in roads if r]
    if roads:
        road_str = " → ".join(roads)
        return f"Follow ORS route via {road_str} (~{duration_hours:.1f}h)"
    return f"Follow the fastest route suggested by ORS (~{duration_hours:.1f}h)"


def build_itinerary(trip_request: TripRequest):
    """
    Route origin->destination via ORS, segment by days, enrich, and estimate costs.
    """
    origin_coord = geocode_place(trip_request.origin)
    destination_coord = geocode_place(trip_request.destination)

    if _haversine_km(origin_coord, destination_coord) < 0.5:
        # Zero-distance case: create local exploration days without routing call.
        debug("zero-distance itinerary; skipping routing")
        origin_stop = reverse_geocode(origin_coord)
        origin_stop.is_origin = True
        origin_stop.is_destination = True
        stops = [origin_stop]
        labels = allocate_day_labels(trip_request.total_days, stops, trip_request.exploration_level, {})
        day_plans = []
        for idx, label in enumerate(labels, start=1):
            day_plans.append(
                build_day_plan(
                    day_index=idx,
                    day_type="rest" if label == "drive" else label,  # treat drive as rest when no distance
                    date=trip_request.start_date,
                    from_stop=origin_stop,
                    to_stop=origin_stop,
                    segment=None,
                    month=trip_request.month,
                    exploration_level=trip_request.exploration_level,
                    country_food_db=load_foods(),
                    climate_db=load_climate_baselines(),
                )
            )
        costs = estimate_costs(
            total_distance_km=0.0,
            nights=max(len(day_plans) - 1, 0),
            days=len(day_plans),
            travelers=trip_request.travelers,
            country_mix=[origin_stop.country] if origin_stop.country else ["XX"],
            season_month=trip_request.month or (trip_request.start_date.month if trip_request.start_date else 6),
            fuel_baselines=load_fuel_baselines(),
            cost_baselines=load_cost_baselines(),
        )
        validate_itinerary(trip_request, day_plans, 0.0)
        return stops, day_plans, costs

    route = get_route(origin_coord, destination_coord)
    debug("route summary", route.distance_km, "km", route.duration_hours, "h")

    daily_targets = segment_route_by_days(
        route.coordinates,
        route.distance_km,
        trip_request.total_days,
        trip_request.exploration_level,
    )

    stops: List[Stop] = []
    segments: List[RouteSegment] = []

    previous_coord = origin_coord
    previous_stop = reverse_geocode(origin_coord)
    previous_stop.is_origin = True
    stops.append(previous_stop)

    total_distance = route.distance_km
    cumulative = 0.0
    targets = daily_targets or [total_distance]
    endpoints = pick_segment_endpoints(route.coordinates, targets)
    for i, target in enumerate(targets, start=1):
        current_coord = endpoints[i - 1] if i - 1 < len(endpoints) else destination_coord
        segment_distance = min(target, total_distance) - cumulative
        segment_duration = (segment_distance / total_distance) * route.duration_hours if total_distance else route.duration_hours
        try:
            current_stop = reverse_geocode(current_coord) if i < len(targets) else reverse_geocode(destination_coord)
        except GeocodingError:
            current_stop = Stop(name=f"{current_coord.lat:.3f},{current_coord.lon:.3f}", country=previous_stop.country or "", coord=current_coord)
        if not current_stop.country:
            current_stop.country = previous_stop.country
        if i == len(targets):
            current_stop.is_destination = True

        segments.append(
            RouteSegment(
                start=previous_coord,
                end=current_coord,
                distance_km=segment_distance,
                duration_hours=segment_duration,
                polyline=route.coordinates,
                route_description=_route_description(route.instructions or [], segment_duration),
            )
        )
        stops.append(current_stop)
        previous_coord = current_coord
        previous_stop = current_stop
        cumulative = target

    climate_baselines = load_climate_baselines()
    food_baselines = load_foods()

    poi_scores = {}
    labels = allocate_day_labels(trip_request.total_days, stops, trip_request.exploration_level, poi_scores)
    debug("day labels", labels)

    day_plans: List[DayPlan] = []
    current_stop = stops[0]
    drive_idx = 0
    for day_index, label in enumerate(labels, start=1):
        if label == "drive" and drive_idx < len(segments):
            segment = segments[drive_idx]
            from_stop = stops[drive_idx]
            to_stop = stops[drive_idx + 1]
            current_stop = to_stop
            drive_idx += 1
        else:
            segment = None
            from_stop = current_stop
            to_stop = current_stop
        day_plans.append(
            build_day_plan(
                day_index=day_index,
                day_type=label,
                date=trip_request.start_date,
                from_stop=from_stop,
                to_stop=to_stop,
                segment=segment,
                month=trip_request.month,
                exploration_level=trip_request.exploration_level,
                country_food_db=food_baselines,
                climate_db=climate_baselines,
            )
        )

    fuel_baselines = load_fuel_baselines()
    cost_baselines = load_cost_baselines()
    total_distance_km = sum(plan.distance_km for plan in day_plans)
    nights = max(len(day_plans) - 1, 1)
    country_mix = [stop.country.upper() for stop in stops if stop.country]
    season_month = trip_request.month or (trip_request.start_date.month if trip_request.start_date else 6)

    costs = estimate_costs(
        total_distance_km=total_distance_km,
        nights=nights,
        days=len(day_plans),
        travelers=trip_request.travelers,
        country_mix=country_mix or ["XX"],
        season_month=season_month,
        fuel_baselines=fuel_baselines,
        cost_baselines=cost_baselines,
    )
    validate_itinerary(trip_request, day_plans, route.distance_km)
    return stops, day_plans, costs
