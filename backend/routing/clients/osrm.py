"""OSRM client. Returns routes with per-vertex cumulative miles and (raw car) hours."""

from __future__ import annotations

from dataclasses import dataclass

from django.conf import settings
from django.core.cache import cache

from ..errors import NoRouteError, UpstreamError
from ..geo import METERS_PER_MILE, Coord, cumulative_miles
from .http import get_json

CACHE_TTL_S = 6 * 3600


@dataclass
class OsrmRoute:
    coords: list[Coord]
    cum_miles: list[float]
    cum_hours: list[float]  # raw OSRM (passenger car) hours, before the truck factor

    @property
    def distance_mi(self) -> float:
        return self.cum_miles[-1]

    @property
    def duration_h(self) -> float:
        return self.cum_hours[-1]


def _parse_route(raw: dict) -> OsrmRoute:
    coords = [(float(x), float(y)) for x, y in raw["geometry"]["coordinates"]]
    distances: list[float] = []
    durations: list[float] = []
    for leg in raw.get("legs", []):
        ann = leg.get("annotation") or {}
        distances += ann.get("distance", [])
        durations += ann.get("duration", [])

    if len(distances) == len(durations) == len(coords) - 1 and distances:
        cum_m = [0.0]
        cum_s = [0.0]
        for d, t in zip(distances, durations):
            cum_m.append(cum_m[-1] + d)
            cum_s.append(cum_s[-1] + t)
        cum_mi = [m / METERS_PER_MILE for m in cum_m]
        cum_h = [s / 3600 for s in cum_s]
    else:
        # Annotations missing or misaligned: spread the route totals along the haversine profile.
        haversine = cumulative_miles(coords)
        total = haversine[-1] or 1.0
        cum_mi = [h * (raw["distance"] / METERS_PER_MILE) / total for h in haversine]
        cum_h = [h * (raw["duration"] / 3600) / total for h in haversine]
    return OsrmRoute(coords=coords, cum_miles=cum_mi, cum_hours=cum_h)


def fetch_routes(origin: Coord, destination: Coord, via: Coord | None = None, alternatives: bool = True) -> list[OsrmRoute]:
    points = [origin] + ([via] if via else []) + [destination]
    path = ";".join(f"{lon:.5f},{lat:.5f}" for lon, lat in points)
    key = f"osrm:{path}:{alternatives}"
    cached = cache.get(key)
    if cached is not None:
        return cached

    data = get_json(
        "Routing service (OSRM)",
        f"{settings.OSRM_URL}/route/v1/driving/{path}",
        {
            "alternatives": "3" if alternatives and not via else "false",
            "overview": "full",
            "geometries": "geojson",
            "annotations": "duration,distance",
            "steps": "false",
        },
    )
    code = data.get("code")
    if code in ("NoRoute", "NoSegment"):
        raise NoRouteError("No drivable route was found between those two places.")
    if code != "Ok" or not data.get("routes"):
        raise UpstreamError(f"Routing service (OSRM) returned '{code}': {data.get('message', 'no details')}")

    routes = [_parse_route(r) for r in data["routes"]]
    cache.set(key, routes, CACHE_TTL_S)
    return routes
