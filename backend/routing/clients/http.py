"""Tiny GET helper: timeout, a couple of retries, clear errors."""

from __future__ import annotations

import time

import requests
from django.conf import settings

from ..errors import UpstreamError

USER_AGENT = "weather-aware-truck-routing/1.0"


def get_json(service: str, url: str, params: dict | None = None, retries: int = 2) -> dict | list:
    last: Exception | None = None
    for attempt in range(retries + 1):
        try:
            resp = requests.get(
                url,
                params=params,
                timeout=settings.HTTP_TIMEOUT_S,
                headers={"User-Agent": USER_AGENT},
            )
            if resp.status_code == 400:
                # A 400 will not get better on retry; keep the upstream's explanation.
                raise UpstreamError(f"{service} rejected the request: {resp.text[:200]}")
            if resp.status_code == 429 or resp.status_code >= 500:
                raise requests.HTTPError(f"HTTP {resp.status_code}")
            resp.raise_for_status()
            return resp.json()
        except UpstreamError:
            raise
        except (requests.RequestException, ValueError) as exc:
            last = exc
            if attempt < retries:
                time.sleep(0.4 * (attempt + 1))
    raise UpstreamError(f"{service} is unavailable right now ({last}). Please try again in a moment.")
