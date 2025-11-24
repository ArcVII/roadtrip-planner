import unittest

from app.logic.validation import validate_itinerary
from app.models import (
    Coordinate,
    CostBreakdown,
    DayPlan,
    Stop,
    TripRequest,
)
from app.serializers import itinerary_to_dict


class OutputTests(unittest.TestCase):
    def _sample_itinerary(self):
        trip = TripRequest(
            origin="A",
            destination="B",
            start_date=None,
            total_days=1,
            travelers=2,
            trip_type="one_way",
            exploration_level=0.4,
            month=6,
        )
        stops = [
            Stop("A", "ES", Coordinate(0, 0)),
            Stop("B", "ES", Coordinate(1, 1)),
        ]
        day = DayPlan(
            day_index=1,
            date=None,
            from_stop=stops[0],
            to_stop=stops[1],
            distance_km=100.0,
            drive_time_hours=1.5,
            route_description="Drive A to B",
            poi_stops=[],
            food_suggestions=[],
            lodging_suggestion="",
            notes=["Test"],
        )
        costs = CostBreakdown(
            total_distance_km=100.0,
            fuel_eur=50.0,
            lodging_eur=0.0,
            meals_eur=0.0,
            activities_eur=0.0,
            total_eur_min=40.0,
            total_eur_max=60.0,
        )
        return trip, stops, [day], costs

    def test_itinerary_serializes_to_jsonable_dict(self):
        trip, stops, days, costs = self._sample_itinerary()
        data = itinerary_to_dict(trip, stops, days, costs)
        self.assertIn("trip", data)
        self.assertEqual(data["trip"]["origin"], "A")
        self.assertEqual(len(data["days"]), 1)

    def test_validator_accepts_consistent_itinerary(self):
        trip, stops, days, costs = self._sample_itinerary()
        validate_itinerary(trip, days, route_distance_km=100.0)


if __name__ == "__main__":
    unittest.main()
