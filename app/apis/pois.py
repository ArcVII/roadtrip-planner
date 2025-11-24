import os
import time
from typing import List, Optional

import requests

from app.exceptions import POIError
from app.models import Coordinate, Poi
from app.utils.cache import load_cache, save_cache
from app.utils.logger import debug

BASE_URL = "https://api.opentripmap.com/0.1/en/places"
_CACHE_FILE = "pois.json"


def _cache_key(coord: Coordinate, kinds: str, radius_m: int, limit: int) -> str:
    return str(
        (
            round(coord.lat, 4),
            round(coord.lon, 4),
            int(radius_m),
            kinds or "",
            int(limit),
        )
    )


def _fetch_detail(xid: str, api_key: str) -> Optional[str]:
    url = f"{BASE_URL}/xid/{xid}"
    params = {"apikey": api_key}
    for attempt in range(2):
        try:
            resp = requests.get(url, params=params, timeout=15)
        except requests.RequestException:
            return None
        if resp.status_code == 429 and attempt == 0:
            time.sleep(1.0)
            continue
        if resp.status_code != 200:
            return None
        data = resp.json()
        if not isinstance(data, dict):
            return None
        desc = None
        if "wikipedia_extracts" in data and data["wikipedia_extracts"]:
            desc = data["wikipedia_extracts"].get("text")
        if not desc and "info" in data and data["info"]:
            desc = data["info"].get("descr")
        return desc
    return None


# OpenTripMap POI client
def get_pois_near(coord: Coordinate, kinds: str, radius_m: int, limit: int) -> List[Poi]:
    """
    kinds: 'cultural,architecture,other' etc.
    radius_m: e.g. 20000 for 20 km
    """
    cache = load_cache(_CACHE_FILE)
    key = _cache_key(coord, kinds, radius_m, limit)
    if key in cache:
        return [
            Poi(
                name=item["name"],
                kind=item.get("kind", ""),
                coord=Coordinate(lat=item["lat"], lon=item["lon"]),
                short_desc=item.get("short_desc"),
            )
            for item in cache[key]
        ]

    api_key = os.getenv("OPENTRIPMAP_API_KEY")
    if not api_key:
        raise POIError("Missing OPENTRIPMAP_API_KEY environment variable.")

    params = {
        "apikey": api_key,
        "radius": radius_m,
        "lon": coord.lon,
        "lat": coord.lat,
        "limit": limit,
        "kinds": kinds,
        "format": "geojson",
    }
    url = f"{BASE_URL}/radius"

    response = None
    for attempt in range(2):
        try:
            response = requests.get(url, params=params, timeout=20)
        except requests.RequestException as exc:
            raise POIError(f"POI request failed: {exc}") from exc
        if response.status_code in (429, 500, 503) and attempt == 0:
            time.sleep(1.0)
            continue
        break

    if response is None or response.status_code != 200:
        snippet = response.text[:200] if response and response.text else ""
        raise POIError(f"POI fetch failed ({response.status_code if response else 'no response'}): {snippet}")

    try:
        data = response.json()
    except ValueError as exc:
        raise POIError("POI response was not valid JSON") from exc

    features = data.get("features") if isinstance(data, dict) else None
    if not features:
        return []

    pois: List[Poi] = []
    for feature in features:
        props = feature.get("properties", {}) if isinstance(feature, dict) else {}
        geom = feature.get("geometry", {}) if isinstance(feature, dict) else {}
        coords = geom.get("coordinates") or []
        if len(coords) < 2:
            continue
        lon, lat = coords[0], coords[1]
        name = props.get("name") or props.get("otm") or "POI"
        kind = props.get("kinds", "").split(",")[0] if props.get("kinds") else ""
        desc = None
        if props.get("xid"):
            desc = _fetch_detail(props["xid"], api_key)
        pois.append(
            Poi(
                name=name,
                kind=kind,
                coord=Coordinate(lat=lat, lon=lon),
                short_desc=desc,
            )
        )

    cache[key] = [
        {"name": p.name, "kind": p.kind, "lat": p.coord.lat, "lon": p.coord.lon, "short_desc": p.short_desc}
        for p in pois
    ]
    save_cache(_CACHE_FILE, cache)
    debug("pois", coord.lat, coord.lon, "radius", radius_m, "kinds", kinds, "found", len(pois))
    return pois
