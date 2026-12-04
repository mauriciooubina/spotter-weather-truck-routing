"""Checkpoint sampling along a route polyline and per-route summaries (no I/O)."""

from __future__ import annotations

import bisect
from dataclasses import dataclass

from .geo import Coord
from .risk import Risk


@dataclass(frozen=True)
class Sample:
    mile: float
    lon: float
    lat: float
    duration_h: float  # elapsed driving time from departure to this point


def sample_checkpoints(
    coords: list[Coord],
    cum_miles: list[float],
    cum_hours: list[float],
    every_mi: float,
) -> list[Sample]:
    """Points at mile 0, every_mi, 2*every_mi, ... plus the destination.

    `cum_miles[i]` / `cum_hours[i]` are cumulative distance/time at `coords[i]`.
    Positions and times are linearly interpolated inside the enclosing segment.
    The destination is always included (unless it coincides with the last multiple).
    """
    if every_mi <= 0:
        raise ValueError("every_mi must be positive")
    if not (len(coords) == len(cum_miles) == len(cum_hours)) or len(coords) < 2:
        raise ValueError("coords, cum_miles and cum_hours must have the same length (>= 2)")

    total = cum_miles[-1]
    targets: list[float] = []
    k = 0
    while k * every_mi < total - 1e-9:
        targets.append(k * every_mi)
        k += 1
    targets.append(total)

    samples: list[Sample] = []
    for target in targets:
        i = min(max(bisect.bisect_right(cum_miles, target) - 1, 0), len(coords) - 2)
        seg = cum_miles[i + 1] - cum_miles[i]
        t = 0.0 if seg <= 0 else min(max((target - cum_miles[i]) / seg, 0.0), 1.0)
        lon = coords[i][0] + t * (coords[i + 1][0] - coords[i][0])
        lat = coords[i][1] + t * (coords[i + 1][1] - coords[i][1])
        hours = cum_hours[i] + t * (cum_hours[i + 1] - cum_hours[i])
        samples.append(Sample(mile=target, lon=lon, lat=lat, duration_h=hours))
    return samples


def summarize_route(miles: list[float], levels: list[Risk]) -> dict:
    """Miles per risk level and average risk (Low=0 ... No Travel=4).

    Each checkpoint represents the stretch from its own mile to the next checkpoint;
    the final checkpoint (the destination) represents no distance but still counts
    in the average.
    """
    if len(miles) != len(levels) or not miles:
        raise ValueError("miles and levels must be non-empty and the same length")
    by_level = {risk: 0.0 for risk in Risk}
    for i, level in enumerate(levels):
        if i + 1 < len(miles):
            by_level[level] += miles[i + 1] - miles[i]
    return {
        "miles_by_level": {risk.name.lower(): round(by_level[risk], 1) for risk in Risk},
        "avg_risk": round(sum(int(level) for level in levels) / len(levels), 3),
        "max_risk": max(levels).name.lower(),
    }
