import math
from typing import List, Optional, Sequence

from app.models import Coordinate
from app.utils.logger import debug


def _haversine_km(a: Coordinate, b: Coordinate) -> float:
    r = 6371.0
    lat1 = math.radians(a.lat)
    lat2 = math.radians(b.lat)
    dlat = lat2 - lat1
    dlon = math.radians(b.lon - a.lon)
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


# Split the route into daily segments and endpoints
def compute_max_daily_hours(exploration_level: float) -> float:
    """0 → 7h, 1 → 3h (linear interpolation)."""
    return 7.0 - 4.0 * exploration_level


def segment_route_by_days(
    polyline: List[Coordinate],
    total_distance_km: float,
    total_days: int,
    exploration_level: float,
    avg_speed_kmh: float = 90.0,
) -> list[float]:
    """
    Return a list of target cumulative distances (km) where each day should roughly end.
    Example return: [350, 700, 1050, ...] until reaching total_distance_km.
    """
    max_daily_hours = compute_max_daily_hours(exploration_level)
    total_hours = total_distance_km / avg_speed_kmh
    driving_days = max(1, math.ceil(total_hours / max_daily_hours))
    driving_days = min(driving_days, total_days)
    if driving_days == 0:
        return []

    distance_per_day = total_distance_km / driving_days
    targets = [distance_per_day * day for day in range(1, driving_days + 1)]
    debug("segmentation:", "driving_days", driving_days, "targets", targets)
    return targets


def pick_segment_endpoints(
    polyline: List[Coordinate],
    daily_targets_km: list[float],
) -> list[Coordinate]:
    """
    Walk along polyline accumulating distance until crossing each target; record that point.
    """
    endpoints: list[Coordinate] = []
    if not polyline:
        return endpoints
    cumulative = 0.0
    target_idx = 0
    for i in range(1, len(polyline)):
        segment_len = _haversine_km(polyline[i - 1], polyline[i])
        cumulative += segment_len
        while target_idx < len(daily_targets_km) and cumulative >= daily_targets_km[target_idx]:
            endpoints.append(polyline[i])
            target_idx += 1
    while len(endpoints) < len(daily_targets_km):
        endpoints.append(polyline[-1])
    return endpoints


def allocate_day_labels(
    total_days: int,
    stops: Sequence,
    exploration_level: float,
    poi_scores: Optional[dict] = None,
) -> list[str]:
    """
    Return labels like ['drive', 'rest', 'drive_local', ...] sized to total_days.
    """
    driving_segments = max(len(stops) - 1, 0)
    base_drive_labels = ["drive"] * driving_segments
    extra = max(0, total_days - driving_segments)
    rest_days = min(extra, int(round(extra * exploration_level)))
    drive_local_days = max(0, extra - rest_days)

    candidate_indices = list(range(1, len(stops) - 1)) or [len(stops) - 1]
    if poi_scores:
        candidate_indices.sort(key=lambda idx: poi_scores.get(idx, 0), reverse=True)
    else:
        mid = len(candidate_indices) / 2 if candidate_indices else 0
        candidate_indices.sort(key=lambda idx: abs(idx - mid))

    rest_positions = candidate_indices[:rest_days]
    drive_local_positions = candidate_indices[-drive_local_days:] if drive_local_days else []

    labels: list[str] = []
    for i in range(driving_segments):
        labels.append("drive")
        stop_index = i + 1  # after this drive day we reach stop_index
        if stop_index in rest_positions:
            labels.append("rest")
        if stop_index in drive_local_positions:
            labels.append("drive_local")

    while len(labels) < total_days:
        labels.append("rest")

    return labels[:total_days]
