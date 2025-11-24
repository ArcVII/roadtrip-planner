import json
import time
from typing import Any, Dict, Tuple

import requests

from app.exceptions import GeocodingError
from app.models import Coordinate, Stop
from app.utils.cache import load_cache, save_cache
from app.utils.logger import debug


def _cache_key_search(name: str) -> Tuple[str, str]:
    return ("search", name.strip().lower())


def _cache_key_reverse(coord: Coordinate) -> Tuple[str, float, float]:
    return ("reverse", round(coord.lat, 4), round(coord.lon, 4))


def geocode_place(name: str) -> Coordinate:
    """
    Convert a human-readable place name into a Coordinate using Nominatim.
    """
    cache = load_cache("geocoding.json")
    key = _cache_key_search(name)
    if str(key) in cache:
        lat, lon = cache[str(key)]
        return Coordinate(lat=lat, lon=lon)

    url = "https://nominatim.openstreetmap.org/search"
    params = {"q": name, "format": "json", "limit": 1}
    headers = {"User-Agent": "roadtrip-planner/0.1"}

    for attempt in range(2):
        try:
            resp = requests.get(url, params=params, headers=headers, timeout=15)
        except requests.RequestException as exc:
            raise GeocodingError(f"Geocoding request failed: {exc}") from exc
        if resp.status_code == 429 and attempt == 0:
            time.sleep(1.0)
            continue
        break

    if resp.status_code != 200:
        raise GeocodingError(f"Geocoding failed ({resp.status_code}) for {name}")

    try:
        results = resp.json()
    except json.JSONDecodeError as exc:
        raise GeocodingError("Geocoding returned invalid JSON") from exc

    if not results:
        raise GeocodingError(f"No geocoding results for {name}")

    first = results[0]
    try:
        lat = float(first["lat"])
        lon = float(first["lon"])
    except (KeyError, ValueError, TypeError) as exc:
        raise GeocodingError("Geocoding result missing coordinates") from exc

    cache[str(key)] = (lat, lon)
    save_cache("geocoding.json", cache)
    debug("geocode", name, "->", lat, lon)
    return Coordinate(lat=lat, lon=lon)


def reverse_geocode(coord: Coordinate) -> Stop:
    """
    Convert a Coordinate into a Stop (name, country, coord).
    """
    cache = load_cache("geocoding.json")
    key = _cache_key_reverse(coord)
    if str(key) in cache:
        cached = cache[str(key)]
        return Stop(name=cached["name"], country=cached["country"], coord=coord)

    url = "https://nominatim.openstreetmap.org/reverse"
    params = {"lat": coord.lat, "lon": coord.lon, "format": "json", "zoom": 10}
    headers = {"User-Agent": "roadtrip-planner/0.1"}

    for attempt in range(2):
        try:
            resp = requests.get(url, params=params, headers=headers, timeout=15)
        except requests.RequestException as exc:
            raise GeocodingError(f"Reverse geocoding failed: {exc}") from exc
        if resp.status_code == 429 and attempt == 0:
            time.sleep(1.0)
            continue
        break

    if resp.status_code != 200:
        raise GeocodingError(f"Reverse geocoding failed ({resp.status_code}) for {coord}")

    try:
        data = resp.json()
    except json.JSONDecodeError as exc:
        raise GeocodingError("Reverse geocoding returned invalid JSON") from exc

    address = data.get("address") or {}
    name = address.get("town") or address.get("city") or address.get("village") or data.get("display_name")
    country = address.get("country_code") or address.get("country") or ""
    if not name:
        name = f"{coord.lat:.3f},{coord.lon:.3f}"

    stop = Stop(name=name, country=country.upper(), coord=coord)
    cache[str(key)] = {"name": stop.name, "country": stop.country}
    save_cache("geocoding.json", cache)
    debug("reverse geocode", coord.lat, coord.lon, "->", stop.name, stop.country)
    return stop
