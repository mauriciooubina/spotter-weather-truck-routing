"""Open-Meteo hourly forecast, batched (many coordinates per request).

Units are requested explicitly (mph, inch) and verified against `hourly_units` in the
response: if `snowfall` ever comes back in cm it is converted to inches here, so the
rest of the code can assume wind in mph and rain/snow in inches per hour.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone

from django.conf import settings
from django.core.cache import cache

from ..errors import UpstreamError
from ..geo import Coord
from .http import get_json

BATCH_SIZE = 50
CACHE_TTL_S = 15 * 60
HOURLY = "wind_speed_10m,wind_gusts_10m,precipitation,rain,snowfall"
CM_PER_INCH = 2.54


@dataclass
class Forecast:
    start: datetime  # UTC time of index 0
    wind: list[float]  # mph (10 m sustained)
    gust: list[float]  # mph
    rain: list[float]  # in/hr
    snow: list[float]  # in/hr (snow depth per hour, as reported by Open-Meteo)

    def index_at(self, when: datetime) -> int:
        hours = round((when - self.start).total_seconds() / 3600)
        return min(max(hours, 0), len(self.wind) - 1)


def _num(value) -> float:
    return float(value) if value is not None else 0.0


def _parse_location(item: dict) -> Forecast:
    hourly = item["hourly"]
    units = item.get("hourly_units", {})
    snow_factor = 1 / CM_PER_INCH if units.get("snowfall") == "cm" else 1.0
    start = datetime.fromisoformat(hourly["time"][0]).replace(tzinfo=timezone.utc)
    return Forecast(
        start=start,
        wind=[_num(v) for v in hourly["wind_speed_10m"]],
        gust=[_num(v) for v in hourly["wind_gusts_10m"]],
        rain=[_num(v) for v in hourly["rain"]],
        snow=[_num(v) * snow_factor for v in hourly["snowfall"]],
    )


def _fetch_batch(points: list[Coord], hours: int) -> list[Forecast]:
    data = get_json(
        "Weather service (Open-Meteo)",
        settings.OPEN_METEO_URL,
        {
            "latitude": ",".join(f"{lat:.2f}" for _, lat in points),
            "longitude": ",".join(f"{lon:.2f}" for lon, _ in points),
            "hourly": HOURLY,
            "wind_speed_unit": "mph",
            "precipitation_unit": "inch",
            "timezone": "UTC",
            "forecast_hours": hours,
        },
    )
    items = data if isinstance(data, list) else [data]  # a single location returns an object
    if len(items) != len(points):
        raise UpstreamError("Weather service (Open-Meteo) returned an unexpected number of locations.")
    return [_parse_location(i) for i in items]


def fetch_forecasts(points: list[Coord], hours: int) -> list[Forecast]:
    """Forecast for each (lon, lat), starting at the current UTC hour, `hours` hours long.

    Coordinates are rounded to 0.01 degrees (~1 km, finer than the model grid) so nearby
    checkpoints share a request slot and cache entries.
    """
    hours = max(1, min(hours, 16 * 24))
    keys = [(round(lon, 2), round(lat, 2)) for lon, lat in points]
    unique = list(dict.fromkeys(keys))
    cache_bucket = int(datetime.now(timezone.utc).timestamp() // CACHE_TTL_S)

    found: dict[Coord, Forecast] = {}
    missing: list[Coord] = []
    for key in unique:
        hit = cache.get(f"om:{cache_bucket}:{hours}:{key}")
        if hit is not None:
            found[key] = hit
        else:
            missing.append(key)

    batches = [missing[i : i + BATCH_SIZE] for i in range(0, len(missing), BATCH_SIZE)]
    if batches:
        with ThreadPoolExecutor(max_workers=4) as pool:
            for batch, result in zip(batches, pool.map(lambda b: _fetch_batch(b, hours), batches)):
                for key, forecast in zip(batch, result):
                    found[key] = forecast
                    cache.set(f"om:{cache_bucket}:{hours}:{key}", forecast, CACHE_TTL_S)
    return [found[k] for k in keys]
