"""Hourly forecasts from Open-Meteo."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from django.conf import settings
from django.core.cache import cache

from planner.clients import http
from planner.exceptions import ServiceUnavailable
from planner.geo import Point
from planner.risk import Conditions

CACHE_SECONDS = 30 * 60
TIMEZONE_CACHE_SECONDS = 7 * 24 * 3600
LOCATIONS_PER_REQUEST = 100

# Forecast models work on a grid of a few miles, so checkpoints that round to the same
# 0.05 degrees (about 3 miles) can share one forecast.
GRID_DEGREES = 0.05


@dataclass(frozen=True)
class Forecast:
    """Weather for one place. Index 0 of each list is the hour beginning at `start`."""

    start: int  # unix time
    timezone: str
    wind_mph: list[float | None]
    rain_in_hr: list[float | None]
    snow_in_hr: list[float | None]

    def at(self, moment: datetime) -> Conditions:
        """Weather during the hour that contains this moment."""
        hour = int(moment.timestamp() - self.start) // 3600
        if 0 <= hour < len(self.wind_mph):
            values = self.wind_mph[hour], self.rain_in_hr[hour], self.snow_in_hr[hour]
            if None not in values:
                return Conditions(*values)
        # A gap must never be read as calm weather.
        raise ServiceUnavailable("The forecast does not cover the whole trip. Try leaving earlier.")


def fetch_timezone(point: Point) -> str:
    lat, lon = _grid_point(point)
    key = f"timezone:{lat}:{lon}"
    if cached := cache.get(key):
        return cached
    body = _request({"latitude": lat, "longitude": lon, "timezone": "auto", "forecast_days": 1})
    cache.set(key, body["timezone"], TIMEZONE_CACHE_SECONDS)
    return body["timezone"]


def fetch_forecasts(points: list[Point], start: datetime, end: datetime) -> list[Forecast]:
    """One forecast per point, in the same order, covering start to end."""
    # Dates are read in each place's own time zone, so a day either side covers them all.
    first_day = (start.astimezone(UTC) - timedelta(days=1)).date().isoformat()
    last_day = (end.astimezone(UTC) + timedelta(days=1)).date().isoformat()

    cells = [_grid_point(point) for point in points]
    keys = {cell: f"weather:{cell[0]}:{cell[1]}:{first_day}:{last_day}" for cell in cells}
    cached = cache.get_many(keys.values())
    forecasts = {cell: cached[key] for cell, key in keys.items() if key in cached}

    missing = [cell for cell in keys if cell not in forecasts]
    batches = [
        missing[i : i + LOCATIONS_PER_REQUEST]
        for i in range(0, len(missing), LOCATIONS_PER_REQUEST)
    ]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = pool.map(lambda batch: _fetch_batch(batch, first_day, last_day), batches)
        for batch, batch_forecasts in zip(batches, results, strict=True):
            fresh = dict(zip(batch, batch_forecasts, strict=True))
            cache.set_many(
                {keys[cell]: forecast for cell, forecast in fresh.items()}, CACHE_SECONDS
            )
            forecasts.update(fresh)

    return [forecasts[cell] for cell in cells]


def _fetch_batch(cells: list[Point], first_day: str, last_day: str) -> list[Forecast]:
    body = _request(
        {
            "latitude": ",".join(str(lat) for lat, _ in cells),
            "longitude": ",".join(str(lon) for _, lon in cells),
            "hourly": "wind_speed_10m,rain,showers,snowfall",
            "wind_speed_unit": "mph",
            "precipitation_unit": "inch",
            "timeformat": "unixtime",
            "timezone": "auto",
            "start_date": first_day,
            "end_date": last_day,
        }
    )
    # A single location comes back as an object, several as a list.
    return [_parse_forecast(item) for item in (body if isinstance(body, list) else [body])]


def _parse_forecast(item: dict) -> Forecast:
    hourly = item["hourly"]
    # Wind is the value at each hour, but rain and snow are totals for the hour *before* it.
    # Shifting them by one makes every entry describe the hour that starts at its time.
    return Forecast(
        start=hourly["time"][0],
        timezone=item["timezone"],
        wind_mph=hourly["wind_speed_10m"][:-1],
        rain_in_hr=[
            None if rain is None or showers is None else round(rain + showers, 3)
            for rain, showers in zip(hourly["rain"][1:], hourly["showers"][1:], strict=True)
        ],
        snow_in_hr=hourly["snowfall"][1:],
    )


def _request(params: dict):
    response = http.get("weather service", settings.FORECAST_URL, params)
    if not response.ok:
        raise ServiceUnavailable("The weather service could not provide this forecast.")
    return response.json()


def _grid_point(point: Point) -> Point:
    lat, lon = (round(round(value / GRID_DEGREES) * GRID_DEGREES, 2) for value in point)
    return lat, lon
