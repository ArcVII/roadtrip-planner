# Select towns/cities matching the segment endpoints
from app.apis.geocoding import reverse_geocode

def resolve_stops(
    origin: Stop,
    destination: Stop,
    intermediate_points: list[Coordinate],
) -> list[Stop]:
    """
    Reverse geocode each intermediate coordinate.
    If nearest town is too far off-route (e.g. > 40 km), move forward/back a bit along polyline
    or accept a slightly longer/shorter day. Keep it simple for MVP.
    """
