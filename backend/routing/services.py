"""Orchestration: routes -> checkpoints -> weather -> risk -> recommendation."""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

from django.conf import settings

from . import alternatives as alt
from .clients import openmeteo, osrm
from .errors import NoRouteError
from .geo import Coord, simplify
from .heatmap import build_grid
from .recommend import recommend
from .risk import checkpoint_risk, classify_rain, classify_snow, classify_wind, hazard_score
from .sampling import sample_checkpoints, summarize_route

MAX_ROUTES = 3
MAX_DETOUR_RATIO = 1.6  # synthetic alternatives longer than this vs. the shortest are dropped
HEATMAP_HOURS = 49  # slider 0..48


def find_routes(origin: Coord, destination: Coord) -> tuple[list[osrm.OsrmRoute], str | None]:
    """Up to 3 distinct routes. OSRM alternatives first, then via-waypoint detours to fill the gap."""
    routes = osrm.fetch_routes(origin, destination)[:MAX_ROUTES]
    accepted = [r.coords for r in routes]
    # Drop OSRM alternatives that are near-copies of an earlier route.
    unique = [routes[0]]
    for r in routes[1:]:
        if alt.is_distinct(r.coords, [u.coords for u in unique]):
            unique.append(r)
    routes, accepted = unique, [r.coords for r in unique]

    if len(routes) < MAX_ROUTES:
        shortest = min(r.distance_mi for r in routes)
        for via in alt.detour_waypoints(origin, destination):
            if len(routes) >= MAX_ROUTES:
                break
            try:
                candidate = osrm.fetch_routes(origin, destination, via=via, alternatives=False)[0]
            except NoRouteError:
                continue
            if candidate.distance_mi > shortest * MAX_DETOUR_RATIO:
                continue
            if alt.is_distinct(candidate.coords, accepted):
                routes.append(candidate)
                accepted.append(candidate.coords)

    notice = None
    if len(routes) < MAX_ROUTES:
        notice = (
            f"Only {len(routes)} sufficiently different route{'s' if len(routes) != 1 else ''} "
            "could be found between these places (the road network offers no further distinct option)."
        )
    return routes, notice


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def plan(origin: Coord, destination: Coord, departure: datetime, load_lbs: float, every_mi: int, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    factor = settings.TRUCK_TIME_FACTOR
    routes, notice = find_routes(origin, destination)

    sampled = []
    for r in routes:
        hours = [h * factor for h in r.cum_hours]
        sampled.append((r, hours, sample_checkpoints(r.coords, r.cum_miles, hours, every_mi)))

    longest_h = max(h[-1] for _, h, _ in sampled)
    hours_needed = math.ceil((departure + timedelta(hours=longest_h) - now.replace(minute=0, second=0, microsecond=0)).total_seconds() / 3600) + 2
    all_points = [(s.lon, s.lat) for _, _, samples in sampled for s in samples]
    forecasts = iter(openmeteo.fetch_forecasts(all_points, max(hours_needed, 2)))

    out_routes = []
    for r, hours, samples in sampled:
        checkpoints, levels = [], []
        for s in samples:
            eta = departure + timedelta(hours=s.duration_h)
            fc = next(forecasts)
            i = fc.index_at(eta)
            result = checkpoint_risk(fc.wind[i], fc.rain[i], fc.snow[i], load_lbs)
            levels.append(result.level)
            checkpoints.append(
                {
                    "mile": round(s.mile, 1),
                    "lat": round(s.lat, 5),
                    "lon": round(s.lon, 5),
                    "eta": _iso(eta),
                    "wind_mph": round(fc.wind[i], 1),
                    "gust_mph": round(fc.gust[i], 1),
                    "rain_in_hr": round(fc.rain[i], 3),
                    "snow_in_hr": round(fc.snow[i], 3),
                    "risk": result.level.name.lower(),
                    "risk_level": int(result.level),
                    "reason": result.reason,
                }
            )
        out_routes.append(
            {
                "geometry": {"type": "LineString", "coordinates": [[round(x, 5), round(y, 5)] for x, y in simplify(r.coords)]},
                "distance_mi": round(r.distance_mi, 1),
                "duration_h": round(hours[-1], 2),
                "arrival": _iso(departure + timedelta(hours=hours[-1])),
                "checkpoints": checkpoints,
                "summary": summarize_route([s.mile for s in samples], levels),
            }
        )

    best, explanation = recommend(out_routes)
    return {
        "routes": out_routes,
        "recommended_index": best,
        "explanation": explanation,
        "notice": notice,
        "truck_time_factor": factor,
    }


def heatmap(route_lines: list[list[Coord]], load_lbs: float, now: datetime | None = None) -> dict:
    """Risk level (0-4) for every grid point and each forecast hour 0..48 from the current UTC hour."""
    grid = build_grid(route_lines)
    forecasts = openmeteo.fetch_forecasts(grid, HEATMAP_HOURS)
    points = []
    for (lon, lat), fc in zip(grid, forecasts):
        levels = [
            int(max(classify_wind(w, load_lbs), classify_rain(r), classify_snow(s)))
            for w, r, s in zip(fc.wind, fc.rain, fc.snow)
        ][:HEATMAP_HOURS]
        levels += [levels[-1]] * (HEATMAP_HOURS - len(levels))
        scores = [hazard_score(w, r, s, load_lbs) for w, r, s in zip(fc.wind, fc.rain, fc.snow)][:HEATMAP_HOURS]
        scores += [scores[-1]] * (HEATMAP_HOURS - len(scores))
        points.append({"lat": round(lat, 3), "lon": round(lon, 3), "levels": levels, "scores": scores})
    start = forecasts[0].start if forecasts else (now or datetime.now(timezone.utc)).replace(minute=0, second=0, microsecond=0)
    return {"start": _iso(start), "hours": HEATMAP_HOURS, "points": points}
