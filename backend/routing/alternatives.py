"""Helpers to build and filter alternative routes (no I/O)."""

from __future__ import annotations

import math

from .geo import Coord, bearing, haversine_mi, offset_point

CELL_DEG = 0.01  # ~0.7 mi: two routes closer than this on the same road count as overlapping


def _cell(c: Coord) -> tuple[int, int]:
    return (int(c[0] // CELL_DEG), int(c[1] // CELL_DEG))


def overlap_ratio(candidate: list[Coord], existing: list[Coord], samples: int = 200) -> float:
    """Fraction of `candidate` (sampled) lying within ~1 cell of `existing`."""
    index = {_cell(c) for c in existing}
    step = max(1, len(candidate) // samples)
    picked = candidate[::step]
    hits = 0
    for c in picked:
        cx, cy = _cell(c)
        if any((cx + dx, cy + dy) in index for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
            hits += 1
    return hits / len(picked)


def is_distinct(candidate: list[Coord], accepted: list[list[Coord]], max_overlap: float = 0.9) -> bool:
    return all(overlap_ratio(candidate, other) <= max_overlap for other in accepted)


def detour_waypoints(origin: Coord, destination: Coord, fractions: tuple[float, ...] = (0.08, 0.16)) -> list[Coord]:
    """Midpoint displaced perpendicular to the origin->destination line, +/- each fraction of its length."""
    dist = haversine_mi(origin, destination)
    mid = ((origin[0] + destination[0]) / 2, (origin[1] + destination[1]) / 2)
    heading = bearing(origin, destination)
    points: list[Coord] = []
    for frac in fractions:
        for side in (math.pi / 2, -math.pi / 2):
            points.append(offset_point(mid, heading + side, dist * frac))
    return points
