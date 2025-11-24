# Orchestrate helpers (deprecated; use itinerary_runner.build_itinerary)
from app.logic.segmentation import allocate_day_labels
from app.models import Stop


def allocate_days(total_days: int, driving_segments: int, stops: list[Stop]) -> list[str]:
    """
    Compatibility wrapper around allocate_day_labels.
    """
    return allocate_day_labels(total_days, stops, exploration_level=0.5)
