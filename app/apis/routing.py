import json
import os
import time
from dataclasses import dataclass
from typing import Any, List, Optional

import requests

from app.exceptions import RoutingError
from app.models import Coordinate
from app.utils.logger import debug


@dataclass
class RouteResult:
    distance_km: float
    duration_hours: float
    geometry: Any
    coordinates: List[Coordinate]
    instructions: Optional[list] = None


def _to_lon_lat(coord: Coordinate) -> list[float]:
    return [coord.lon, coord.lat]


def _geometry_to_coordinates(geometry: Any) -> List[Coordinate]:
    """
    ORS returns GeoJSON-like geometry when geometry_format=geojson.
    Convert coordinates [[lon, lat], ...] into Coordinate instances.
    """
    if not isinstance(geometry, dict):
        return []
    coords = geometry.get("coordinates")
    if not isinstance(coords, list):
        return []
    converted: List[Coordinate] = []
    for pair in coords:
        if (
            isinstance(pair, (list, tuple))
            and len(pair) == 2
            and isinstance(pair[0], (int, float))
            and isinstance(pair[1], (int, float))
        ):
            lon, lat = pair
            converted.append(Coordinate(lat=lat, lon=lon))
    return converted


def get_route(
    origin: Coordinate,
    destination: Coordinate,
    profile: str = "driving-car",
) -> RouteResult:
    """
    Call ORS /v2/directions/{profile} and return distance/duration/geometry.
    Raises RoutingError on any failure.
    """
    api_key = os.getenv("ORS_API_KEY")
    if not api_key:
        raise RoutingError("Missing ORS_API_KEY environment variable for routing.")

    base_url = os.getenv("ORS_BASE_URL", "https://api.openrouteservice.org").rstrip("/")
    url = f"{base_url}/v2/directions/{profile}"

    payload = {
        "coordinates": [
            _to_lon_lat(origin),
            _to_lon_lat(destination),
        ],
        "instructions": True,
        "instructions_format": "text",
        "format": "geojson",
    }
    headers = {
        "Authorization": api_key,
        "Content-Type": "application/json",
    }

    response = None
    for attempt in range(2):
        try:
            response = requests.post(url, json=payload, headers=headers, timeout=30)
        except requests.RequestException as exc:
            raise RoutingError(f"Routing request failed: {exc}") from exc
        if response.status_code in (429, 500, 502, 503, 504) and attempt == 0:
            time.sleep(1.0)
            continue
        break

    if response is None or response.status_code < 200 or response.status_code >= 300:
        snippet = response.text[:200] if response and response.text else ""
        raise RoutingError(f"Routing failed ({response.status_code if response else 'no response'}): {snippet}")

    try:
        data = response.json()
    except json.JSONDecodeError as exc:
        raise RoutingError(f"Routing response was not valid JSON: {exc}") from exc

    routes = data.get("routes")
    if not routes or not isinstance(routes, list):
        raise RoutingError("Routing response missing 'routes'.")

    first = routes[0]
    summary = first.get("summary") if isinstance(first, dict) else None
    if not summary:
        raise RoutingError("Routing response missing route summary.")

    distance_m = summary.get("distance")
    duration_s = summary.get("duration")
    if distance_m is None or duration_s is None:
        raise RoutingError("Routing response missing distance or duration.")
    try:
        distance_km = float(distance_m) / 1000.0
        duration_hours = float(duration_s) / 3600.0
    except (TypeError, ValueError) as exc:
        raise RoutingError("Routing response returned non-numeric distance/duration.") from exc

    if distance_km <= 0 or duration_hours <= 0:
        raise RoutingError("Routing returned non-positive distance or duration.")

    geometry = first.get("geometry")
    if geometry is None:
        raise RoutingError("Routing response missing geometry.")

    instructions = first.get("segments")
    debug("routing distance km", distance_km, "duration h", duration_hours)
    coords = _geometry_to_coordinates(geometry)
    return RouteResult(
        distance_km=distance_km,
        duration_hours=duration_hours,
        geometry=geometry,
        coordinates=coords,
        instructions=instructions,
    )
