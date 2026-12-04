"""Pure risk classification (no I/O).

Threshold boundaries (the brief's table lists shared endpoints such as "0.10-0.25"
and "0.25-0.50", so the convention is documented here):

* Wind: ``[25, 35)`` Moderate, ``[35, 45)`` High, ``[45, 55)`` Severe, ``>= 55`` No Travel.
* Rain / Snow: the lower bound of each band is **inclusive** (0.10 in/hr is Moderate,
  0.25 is High, 0.50 is Severe) and No Travel is strictly ``>`` its limit
  (1.00 in/hr rain and 3.0 in/hr snow are still Severe).
* Load rules (strict ``>``): 45-54 mph with more than 30,000 lb is No Travel;
  35-44 mph with more than 40,000 lb is Severe.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum


class Risk(IntEnum):
    LOW = 0
    MODERATE = 1
    HIGH = 2
    SEVERE = 3
    NO_TRAVEL = 4

    @property
    def label(self) -> str:
        return self.name.replace("_", " ").title()


WIND_MODERATE, WIND_HIGH, WIND_SEVERE, WIND_NO_TRAVEL = 25.0, 35.0, 45.0, 55.0
HEAVY_LOAD_SEVERE_WIND_LBS = 40_000  # 35-44 mph above this -> Severe
HEAVY_LOAD_NO_TRAVEL_WIND_LBS = 30_000  # 45-54 mph above this -> No Travel

# (moderate_from, high_from, severe_from, no_travel_above)
RAIN_BANDS = (0.10, 0.25, 0.50, 1.00)
SNOW_BANDS = (0.5, 1.0, 2.0, 3.0)


@dataclass(frozen=True)
class RiskResult:
    level: Risk
    reason: str


def _classify_precip(value: float, bands: tuple[float, float, float, float]) -> Risk:
    moderate, high, severe, no_travel = bands
    if value > no_travel:
        return Risk.NO_TRAVEL
    if value >= severe:
        return Risk.SEVERE
    if value >= high:
        return Risk.HIGH
    if value >= moderate:
        return Risk.MODERATE
    return Risk.LOW


def classify_rain(in_per_hr: float) -> Risk:
    return _classify_precip(in_per_hr, RAIN_BANDS)


def classify_snow(in_per_hr: float) -> Risk:
    return _classify_precip(in_per_hr, SNOW_BANDS)


def classify_wind(mph: float, load_lbs: float) -> Risk:
    if mph >= WIND_NO_TRAVEL:
        return Risk.NO_TRAVEL
    if mph >= WIND_SEVERE:
        return Risk.NO_TRAVEL if load_lbs > HEAVY_LOAD_NO_TRAVEL_WIND_LBS else Risk.SEVERE
    if mph >= WIND_HIGH:
        return Risk.SEVERE if load_lbs > HEAVY_LOAD_SEVERE_WIND_LBS else Risk.HIGH
    if mph >= WIND_MODERATE:
        return Risk.MODERATE
    return Risk.LOW


def checkpoint_risk(wind_mph: float, rain_in_hr: float, snow_in_hr: float, load_lbs: float) -> RiskResult:
    """Worst of the three conditions wins; ties keep wind, then rain, then snow."""
    candidates = [
        (classify_wind(wind_mph, load_lbs), f"Wind {wind_mph:.0f} mph"),
        (classify_rain(rain_in_hr), f"Rain {rain_in_hr:.2f} in/hr"),
        (classify_snow(snow_in_hr), f"Snow {snow_in_hr:.2f} in/hr"),
    ]
    level, detail = candidates[0]
    for cand_level, cand_detail in candidates[1:]:
        if cand_level > level:
            level, detail = cand_level, cand_detail
    if level == Risk.LOW:
        return RiskResult(level, "Conditions within safe limits")
    if detail.startswith("Wind") and level >= Risk.SEVERE and WIND_HIGH <= wind_mph < WIND_NO_TRAVEL:
        detail += f" with a {load_lbs:,.0f} lb load"
    return RiskResult(level, f"{detail}: {level.label}")


def hazard_score(wind_mph: float, rain_in_hr: float, snow_in_hr: float, load_lbs: float) -> float:
    """Continuous 0-1 severity for the heatmap: share of the No Travel threshold.

    max(wind/55, rain/1.0, snow/3.0) clamped to [0, 1]; the load rules lift the wind
    share to at least 0.8 (Severe) or 1.0 (No Travel) so heavy loads read hotter.
    """
    score = max(wind_mph / WIND_NO_TRAVEL, rain_in_hr / RAIN_BANDS[3], snow_in_hr / SNOW_BANDS[3])
    wind_level = classify_wind(wind_mph, load_lbs)
    if wind_level == Risk.NO_TRAVEL:
        score = 1.0
    elif wind_level == Risk.SEVERE:
        score = max(score, 0.8)
    return round(min(max(score, 0.0), 1.0), 2)
