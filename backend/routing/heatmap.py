"""Heatmap grid around the candidate routes (no I/O)."""

from __future__ import annotations

import math

from .geo import Coord, bearing, cumulative_miles, offset_point

BUFFER_MI = 15.0
MIN_STEP_MI = 10.0
DEDUPE_DEG = 0.1  # ~7 mi


def _along(coords: list[Coord], step_mi: float) -> list[tuple[Coord, float]]:
    cum = cumulative_miles(coords)
    out: list[tuple[Coord, float]] = []
    target, j = 0.0, 0
    while target <= cum[-1]:
        while j < len(cum) - 2 and cum[j + 1] < target:
            j += 1
        seg = cum[j + 1] - cum[j]
        t = 0.0 if seg <= 0 else min(max((target - cum[j]) / seg, 0), 1)
        point = (coords[j][0] + t * (coords[j + 1][0] - coords[j][0]), coords[j][1] + t * (coords[j + 1][1] - coords[j][1]))
        out.append((point, bearing(coords[j], coords[j + 1])))
        target += step_mi
    return out


def build_grid(routes: list[list[Coord]], max_points: int = 240, buffer_mi: float = BUFFER_MI) -> list[Coord]:
    """Points every ~10 mi along each route, plus one on each side at +/- buffer_mi.

    Near-duplicates (shared road sections) are merged; if the grid is too large the
    step grows until it fits `max_points`, so long trips are sampled more coarsely.
    """
    step = MIN_STEP_MI
    while True:
        seen: dict[tuple[int, int], Coord] = {}
        for coords in routes:
            for point, heading in _along(coords, step):
                for offset in (0.0, buffer_mi, -buffer_mi):
                    p = point if offset == 0 else offset_point(point, heading + math.pi / 2, offset)
                    seen.setdefault((round(p[0] / DEDUPE_DEG), round(p[1] / DEDUPE_DEG)), p)
        if len(seen) <= max_points or step > 400:
            return list(seen.values())
        step *= 1.25
