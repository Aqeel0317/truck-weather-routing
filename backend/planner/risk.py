"""Weather risk rules from the assessment brief."""

from bisect import bisect_right
from dataclasses import dataclass
from enum import IntEnum


class Risk(IntEnum):
    LOW = 0
    MODERATE = 1
    HIGH = 2
    SEVERE = 3
    NO_TRAVEL = 4


@dataclass(frozen=True)
class Conditions:
    wind_mph: float
    rain_in_hr: float
    snow_in_hr: float


# Where Moderate, High, Severe and No Travel begin.
WIND_LIMITS = (25, 35, 45, 55)
RAIN_LIMITS = (0.10, 0.25, 0.50, 1.00)
SNOW_LIMITS = (0.5, 1.0, 2.0, 3.0)

NO_TRAVEL_LOAD_LB = 30_000
SEVERE_LOAD_LB = 40_000


def wind_risk(mph: float, load_lb: float) -> Risk:
    risk = Risk(bisect_right(WIND_LIMITS, mph))
    if risk is Risk.SEVERE and load_lb > NO_TRAVEL_LOAD_LB:
        return Risk.NO_TRAVEL
    if risk is Risk.HIGH and load_lb > SEVERE_LOAD_LB:
        return Risk.SEVERE
    return risk


def rain_risk(inches_per_hour: float) -> Risk:
    return _precipitation_risk(inches_per_hour, RAIN_LIMITS)


def snow_risk(inches_per_hour: float) -> Risk:
    return _precipitation_risk(inches_per_hour, SNOW_LIMITS)


def _precipitation_risk(rate: float, limits: tuple[float, ...]) -> Risk:
    # Unlike wind (>= 55), rain and snow only become No Travel *above* the last limit.
    if rate == limits[-1]:
        return Risk.SEVERE
    return Risk(bisect_right(limits, rate))


def checkpoint_risk(conditions: Conditions, load_lb: float) -> Risk:
    return max(
        wind_risk(conditions.wind_mph, load_lb),
        rain_risk(conditions.rain_in_hr),
        snow_risk(conditions.snow_in_hr),
    )


def heat_value(conditions: Conditions, load_lb: float) -> float:
    """Risk as a continuous number for the heatmap.

    The whole part is always the checkpoint's risk level. The fraction says how far the
    weather has moved towards the next level, so the map can show conditions building up.
    """
    wind, rain, snow = conditions.wind_mph, conditions.rain_in_hr, conditions.snow_in_hr
    return max(
        wind_risk(wind, load_lb) + _progress_in_band(wind, WIND_LIMITS),
        rain_risk(rain) + _progress_in_band(rain, RAIN_LIMITS),
        snow_risk(snow) + _progress_in_band(snow, SNOW_LIMITS),
    )


def _progress_in_band(value: float, limits: tuple[float, ...]) -> float:
    band = bisect_right(limits, value)
    if band == len(limits):
        return 0.0
    lower = limits[band - 1] if band else 0
    # Capped below 1 so that rounding can never push a value into the next level.
    return min(round((value - lower) / (limits[band] - lower), 2), 0.99)
