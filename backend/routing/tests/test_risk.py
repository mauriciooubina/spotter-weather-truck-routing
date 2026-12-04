import pytest

from routing.risk import Risk, checkpoint_risk, classify_rain, classify_snow, classify_wind, hazard_score

L, M, H, S, N = Risk.LOW, Risk.MODERATE, Risk.HIGH, Risk.SEVERE, Risk.NO_TRAVEL


@pytest.mark.parametrize(
    "mph,load,expected",
    [
        (0, 10_000, L),
        (24.9, 50_000, L),
        (25, 50_000, M),
        (34.9, 10_000, M),
        (34.9, 50_000, M),
        # 35-44 mph: Severe only when load > 40,000 lb
        (35, 30_000, H),
        (35, 30_001, H),
        (35, 40_000, H),
        (35, 40_001, S),
        (44.9, 40_000, H),
        (44.9, 40_001, S),
        # 45-54 mph: Severe, but No Travel when load > 30,000 lb
        (45, 30_000, S),
        (45, 30_001, N),
        (54.9, 30_000, S),
        (54.9, 30_001, N),
        (54.9, 40_001, N),
        # >= 55 mph: No Travel with any load
        (55, 0, N),
        (55, 30_000, N),
        (80, 1_000, N),
    ],
)
def test_wind_with_load(mph, load, expected):
    assert classify_wind(mph, load) == expected


@pytest.mark.parametrize(
    "value,expected",
    [
        (0, L), (0.099, L),
        (0.10, M), (0.249, M),   # lower bound inclusive
        (0.25, H), (0.499, H),
        (0.50, S), (1.00, S),    # 1.00 is still Severe: No Travel is strictly > 1.00
        (1.001, N), (5, N),
    ],
)
def test_rain_edges(value, expected):
    assert classify_rain(value) == expected


@pytest.mark.parametrize(
    "value,expected",
    [
        (0, L), (0.49, L),
        (0.5, M), (0.99, M),
        (1.0, H), (1.99, H),
        (2.0, S), (3.0, S),      # 3.0 is still Severe: No Travel is strictly > 3.0
        (3.01, N),
    ],
)
def test_snow_edges(value, expected):
    assert classify_snow(value) == expected


def test_checkpoint_takes_worst_condition():
    result = checkpoint_risk(wind_mph=10, rain_in_hr=0.3, snow_in_hr=0.6, load_lbs=20_000)
    assert result.level == H
    assert "Rain" in result.reason

    result = checkpoint_risk(wind_mph=40, rain_in_hr=0.0, snow_in_hr=0.0, load_lbs=45_000)
    assert result.level == S
    assert "45,000 lb" in result.reason


def test_checkpoint_low_has_reason():
    result = checkpoint_risk(5, 0, 0, 10_000)
    assert result.level == L and result.reason


def test_checkpoint_tie_keeps_wind_first():
    result = checkpoint_risk(wind_mph=26, rain_in_hr=0.1, snow_in_hr=0.5, load_lbs=1)
    assert result.level == M and result.reason.startswith("Wind")


@pytest.mark.parametrize(
    "wind,rain,snow,load,expected",
    [
        (0, 0, 0, 10_000, 0.0),
        (27.5, 0, 0, 10_000, 0.5),
        (10, 0.5, 0, 10_000, 0.5),
        (10, 0, 1.5, 10_000, 0.5),
        (10, 2.0, 0, 10_000, 1.0),   # clamped
        (40, 0, 0, 20_000, 0.73),
        (40, 0, 0, 45_000, 0.8),     # Severe by load
        (50, 0, 0, 35_000, 1.0),     # No Travel by load
        (20, 0.1, 0.3, 10_000, 0.36),
    ],
)
def test_hazard_score(wind, rain, snow, load, expected):
    assert hazard_score(wind, rain, snow, load) == expected
