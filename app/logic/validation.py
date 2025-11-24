from typing import List

from app.exceptions import ItineraryBuildError
from app.models import DayPlan, TripRequest


def validate_itinerary(trip_request: TripRequest, day_plans: List[DayPlan], route_distance_km: float) -> None:
    if len(day_plans) != trip_request.total_days:
        raise ItineraryBuildError(f"Expected {trip_request.total_days} days, got {len(day_plans)}")

    total_day_distance = sum(max(plan.distance_km, 0) for plan in day_plans)
    if route_distance_km > 0:
        if abs(total_day_distance - route_distance_km) > max(50.0, route_distance_km * 0.25):
            raise ItineraryBuildError("Itinerary day distances do not align with route distance.")

    for plan in day_plans:
        if plan.distance_km < 0 or plan.drive_time_hours < 0:
            raise ItineraryBuildError(f"Negative distance/duration in day {plan.day_index}")
        if "rest" in plan.route_description.lower() and plan.distance_km > 5:
            raise ItineraryBuildError(f"Rest day {plan.day_index} has unexpected distance.")
        if not plan.route_description:
            plan.route_description = "Route details pending."
        if not plan.notes:
            plan.notes = ["Notes pending."]

    # Ensure at least one highlight
    if all((not plan.poi_stops) and (not plan.notes) for plan in day_plans):
        raise ItineraryBuildError("Itinerary lacks highlights or notes.")
