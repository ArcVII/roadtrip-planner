class RoutingError(Exception):
    """Raised when routing fails."""


class GeocodingError(Exception):
    """Raised when geocoding fails."""


class POIError(Exception):
    """Raised when POI fetch fails."""


class ItineraryBuildError(Exception):
    """Raised when itinerary validation fails."""
