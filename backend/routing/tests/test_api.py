from datetime import datetime, timedelta, timezone

import pytest
import requests
from rest_framework.test import APIClient

from routing import services
from routing.clients import http, openmeteo, osrm
from routing.errors import UpstreamError
from routing.geo import cumulative_miles
from routing.clients.openmeteo import Forecast

START = datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc)


def make_route(lat_offset=0.0, n=60):
    coords = [(-90 + i * 0.1, 40.0 + lat_offset * (1 - abs(i - n / 2) / (n / 2))) for i in range(n)]
    miles = cumulative_miles(coords)
    return osrm.OsrmRoute(coords=coords, cum_miles=miles, cum_hours=[m / 55 for m in miles])


def flat_forecast(wind=5.0, rain=0.0, snow=0.0, hours=60):
    return Forecast(START, [wind] * hours, [wind + 5] * hours, [rain] * hours, [snow] * hours)


@pytest.fixture
def fake_upstreams(monkeypatch):
    routes = [make_route(0), make_route(1.5), make_route(-1.5)]
    monkeypatch.setattr(services.osrm, "fetch_routes", lambda *a, **k: routes)
    state = {"calls": 0, "wind": 5.0}

    def fake_forecasts(points, hours):
        state["calls"] += 1
        return [flat_forecast(wind=state["wind"], hours=max(hours, 60)) for _ in points]

    monkeypatch.setattr(services.openmeteo, "fetch_forecasts", fake_forecasts)
    return state


def body(**over):
    data = {
        "origin": {"lat": 40.0, "lon": -90.0, "label": "A"},
        "destination": {"lat": 40.0, "lon": -84.0, "label": "B"},
        "departure": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
        "load_lbs": 35000,
        "checkpoint_miles": 25,
    }
    data.update(over)
    return data


def test_plan_returns_three_routes_with_checkpoints(fake_upstreams):
    resp = APIClient().post("/api/plan", body(), format="json")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["routes"]) == 3
    assert data["recommended_index"] == 0  # all low risk, route 0 is shortest
    first = data["routes"][0]
    assert first["checkpoints"][0]["mile"] == 0
    assert {"eta", "wind_mph", "rain_in_hr", "snow_in_hr", "risk", "reason"} <= first["checkpoints"][0].keys()
    etas = [c["eta"] for c in first["checkpoints"]]
    assert etas == sorted(etas)
    assert fake_upstreams["calls"] == 1  # one batched weather request for every route


def test_plan_wind_with_heavy_load_triggers_no_travel(fake_upstreams):
    fake_upstreams["wind"] = 50.0
    data = APIClient().post("/api/plan", body(load_lbs=35000), format="json").json()
    assert data["routes"][0]["summary"]["max_risk"] == "no_travel"
    data = APIClient().post("/api/plan", body(load_lbs=20000), format="json").json()
    assert data["routes"][0]["summary"]["max_risk"] == "severe"


@pytest.mark.parametrize(
    "override",
    [
        {"load_lbs": 0},
        {"load_lbs": 90000},
        {"checkpoint_miles": 30},
        {"departure": "2020-01-01T00:00:00Z"},
        {"destination": {"lat": 40.0, "lon": -90.0}},
    ],
)
def test_plan_validation(override, fake_upstreams):
    assert APIClient().post("/api/plan", body(**override), format="json").status_code == 400


def test_plan_upstream_failure_is_502(monkeypatch):
    def boom(*a, **k):
        raise UpstreamError("Routing service (OSRM) is unavailable right now")

    monkeypatch.setattr(services.osrm, "fetch_routes", boom)
    resp = APIClient().post("/api/plan", body(), format="json")
    assert resp.status_code == 502 and "OSRM" in resp.json()["error"]


def test_find_routes_fills_missing_alternatives_with_detours(monkeypatch):
    primary = make_route(0)
    detour = make_route(1.0)

    def fake_fetch(origin, dest, via=None, alternatives=True):
        return [primary] if via is None else [detour]

    monkeypatch.setattr(services.osrm, "fetch_routes", fake_fetch)
    routes, notice = services.find_routes((-90, 40), (-84, 40))
    assert len(routes) >= 2 and routes[0] is primary
    assert notice is None or "Only" in notice


def test_find_routes_reports_when_only_one_route_exists(monkeypatch):
    primary = make_route(0)
    monkeypatch.setattr(services.osrm, "fetch_routes", lambda *a, **k: [primary])
    routes, notice = services.find_routes((-90, 40), (-84, 40))
    assert len(routes) == 1 and "Only 1" in notice


def test_heatmap_returns_49_hours_per_point(fake_upstreams):
    line = [list(c) for c in make_route(0).coords]
    resp = APIClient().post("/api/heatmap", {"routes": [line], "load_lbs": 35000}, format="json")
    assert resp.status_code == 200
    data = resp.json()
    assert data["hours"] == 49 and data["points"]
    assert all(len(p["levels"]) == 49 and len(p["scores"]) == 49 for p in data["points"])
    assert data["points"][0]["scores"][0] == pytest.approx(5 / 55, abs=0.005)


def test_heatmap_levels_follow_load(fake_upstreams):
    fake_upstreams["wind"] = 40.0
    line = [list(c) for c in make_route(0).coords]
    heavy = APIClient().post("/api/heatmap", {"routes": [line], "load_lbs": 45000}, format="json").json()
    light = APIClient().post("/api/heatmap", {"routes": [line], "load_lbs": 20000}, format="json").json()
    assert heavy["points"][0]["levels"][0] == 3  # Severe
    assert light["points"][0]["levels"][0] == 2  # High


def test_openmeteo_snowfall_in_cm_is_converted():
    item = {
        "hourly_units": {"snowfall": "cm"},
        "hourly": {"time": ["2026-12-04T12:00"], "wind_speed_10m": [3], "wind_gusts_10m": [5],
                   "rain": [0.0], "snowfall": [2.54], "precipitation": [0.0]},
    }
    fc = openmeteo._parse_location(item)
    assert fc.snow[0] == pytest.approx(1.0)
    assert fc.start == START
    assert fc.index_at(START + timedelta(hours=7)) == 0  # clamped


def test_openmeteo_snowfall_in_inch_is_kept():
    item = {
        "hourly_units": {"snowfall": "inch"},
        "hourly": {"time": ["2026-12-04T12:00"], "wind_speed_10m": [None], "wind_gusts_10m": [None],
                   "rain": [None], "snowfall": [0.75], "precipitation": [0]},
    }
    fc = openmeteo._parse_location(item)
    assert fc.snow[0] == 0.75 and fc.wind[0] == 0.0


def test_osrm_parse_uses_annotations():
    raw = {
        "distance": 3218.688, "duration": 200,
        "geometry": {"coordinates": [[0, 0], [0.01, 0], [0.02, 0]]},
        "legs": [{"annotation": {"distance": [1609.344, 1609.344], "duration": [100, 100]}}],
    }
    route = osrm._parse_route(raw)
    assert route.cum_miles == pytest.approx([0, 1, 2])
    assert route.cum_hours[-1] == pytest.approx(200 / 3600)


def test_osrm_parse_falls_back_when_annotations_are_misaligned():
    raw = {
        "distance": 3218.688, "duration": 200,
        "geometry": {"coordinates": [[0, 0], [0.01, 0], [0.02, 0]]},
        "legs": [{"annotation": {"distance": [3218.688], "duration": [200]}}],
    }
    route = osrm._parse_route(raw)
    assert route.distance_mi == pytest.approx(2.0)
    assert route.duration_h == pytest.approx(200 / 3600)


def test_http_get_json_wraps_failures(monkeypatch):
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    calls = {"n": 0}

    def fail(*a, **k):
        calls["n"] += 1
        raise requests.ConnectionError("down")

    monkeypatch.setattr(http.requests, "get", fail)
    with pytest.raises(UpstreamError, match="Open-Meteo"):
        http.get_json("Weather service (Open-Meteo)", "http://x")
    assert calls["n"] == 3  # 1 try + 2 retries
