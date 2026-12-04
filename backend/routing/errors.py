class UpstreamError(Exception):
    """An external service (OSRM, Photon, Open-Meteo) failed; surfaced as HTTP 502."""


class NoRouteError(Exception):
    """The routing engine found no drivable route between the points; surfaced as HTTP 422."""
