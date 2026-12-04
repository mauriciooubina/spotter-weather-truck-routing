"""Small geodesic helpers (no I/O)."""

from __future__ import annotations

import math

EARTH_RADIUS_MI = 3958.7613
METERS_PER_MILE = 1609.344

Coord = tuple[float, float]  # (lon, lat), GeoJSON order


def haversine_mi(a: Coord, b: Coord) -> float:
    lon1, lat1, lon2, lat2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_MI * math.asin(math.sqrt(h))


def cumulative_miles(coords: list[Coord]) -> list[float]:
    out = [0.0]
    for prev, cur in zip(coords, coords[1:]):
        out.append(out[-1] + haversine_mi(prev, cur))
    return out


def offset_point(point: Coord, bearing_rad: float, miles: float) -> Coord:
    """Point `miles` away from `point` along `bearing_rad` (0 = north), spherical earth."""
    lon, lat = math.radians(point[0]), math.radians(point[1])
    d = miles / EARTH_RADIUS_MI
    lat2 = math.asin(math.sin(lat) * math.cos(d) + math.cos(lat) * math.sin(d) * math.cos(bearing_rad))
    lon2 = lon + math.atan2(
        math.sin(bearing_rad) * math.sin(d) * math.cos(lat), math.cos(d) - math.sin(lat) * math.sin(lat2)
    )
    return (math.degrees(lon2), math.degrees(lat2))


def bearing(a: Coord, b: Coord) -> float:
    lon1, lat1, lon2, lat2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    y = math.sin(lon2 - lon1) * math.cos(lat2)
    x = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(lon2 - lon1)
    return math.atan2(y, x)


def simplify(coords: list[Coord], tolerance_deg: float = 0.002) -> list[Coord]:
    """Iterative Douglas-Peucker on lon/lat (planar approximation, fine for display geometry)."""
    n = len(coords)
    if n < 3:
        return list(coords)
    keep = [False] * n
    keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        lo, hi = stack.pop()
        (x1, y1), (x2, y2) = coords[lo], coords[hi]
        dx, dy = x2 - x1, y2 - y1
        norm = (dx * dx + dy * dy) ** 0.5
        far, far_d = -1, tolerance_deg
        for i in range(lo + 1, hi):
            x, y = coords[i]
            d = (
                ((x - x1) ** 2 + (y - y1) ** 2) ** 0.5
                if norm == 0
                else abs(dy * (x - x1) - dx * (y - y1)) / norm
            )
            if d > far_d:
                far, far_d = i, d
        if far != -1:
            keep[far] = True
            stack += [(lo, far), (far, hi)]
    return [c for c, k in zip(coords, keep) if k]
