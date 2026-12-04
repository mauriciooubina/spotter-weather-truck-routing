"""Photon (Komoot) geocoder, US results only."""

from __future__ import annotations

from django.conf import settings
from django.core.cache import cache

from .http import get_json


def _label(props: dict) -> str:
    parts = [props.get("name"), props.get("city") if props.get("city") != props.get("name") else None,
             props.get("state")]
    return ", ".join(p for p in parts if p)


def search(query: str, limit: int = 6) -> list[dict]:
    query = query.strip()
    key = f"geocode:{query.lower()}"
    cached = cache.get(key)
    if cached is not None:
        return cached
    data = get_json(
        "Geocoding service (Photon)",
        f"{settings.PHOTON_URL}/api/",
        {"q": query, "limit": 15, "lang": "en"},
    )
    results: list[dict] = []
    seen: set[str] = set()
    for feat in data.get("features", []):
        props = feat.get("properties", {})
        if props.get("countrycode") != "US":
            continue
        lon, lat = feat["geometry"]["coordinates"]
        label = _label(props)
        if not label or label in seen:
            continue
        seen.add(label)
        results.append({"label": label, "lat": lat, "lon": lon})
        if len(results) >= limit:
            break
    cache.set(key, results, 24 * 3600)
    return results
