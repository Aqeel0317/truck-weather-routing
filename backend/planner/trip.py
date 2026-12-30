"""Builds a full trip plan: routes, checkpoints, weather, risk and the recommendation."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from rest_framework.exceptions import ValidationError

from planner.clients.geocoding import Place, find_place
from planner.clients.open_meteo import Forecast, fetch_forecasts, fetch_timezone
from planner.clients.osrm import Route
from planner.geo import Point, distance_miles, simplify
from planner.recommendation import RouteScore, explain_choice, rank_routes
from planner.risk import Risk, checkpoint_risk, heat_value
from planner.route_options import find_route_options

SLIDER_HOURS = 48
MAX_DAYS_AHEAD = 10  # the forecast covers 15 days, which leaves room for the drive itself
MIN_TRIP_MILES = 1
LINE_TOLERANCE_DEGREES = 0.0005  # about 50 yards, invisible on the map


@dataclass(frozen=True)
class TripRequest:
    origin: Place
    destination: Place
    departure: datetime  # without a time zone it means local time at the origin
    load_lb: float
    interval_miles: int


@dataclass(frozen=True)
class Checkpoint:
    mile: float
    point: Point
    eta: datetime
    stretch_miles: float  # length of road this checkpoint speaks for


def plan_trip(trip: TripRequest) -> dict:
    origin = locate(trip.origin, "origin")
    destination = locate(trip.destination, "destination")
    if distance_miles(origin.point, destination.point) < MIN_TRIP_MILES:
        raise ValidationError({"destination": "Origin and destination are the same place."})

    departure = localize_departure(trip.departure, fetch_timezone(origin.point))
    routes = find_route_options(origin.point, destination.point)
    checkpoints = [place_checkpoints(route, departure, trip.interval_miles) for route in routes]
    forecasts = _forecasts_for(checkpoints, departure)

    plans = [
        _describe_route(route_id, route, stops, route_forecasts, departure, trip.load_lb)
        for route_id, route, stops, route_forecasts in zip(
            "ABC", routes, checkpoints, forecasts, strict=False
        )
    ]
    ranked = rank_routes([_score(plan) for plan in plans])

    return {
        "origin": _place_json(origin),
        "destination": _place_json(destination),
        "departure": departure.isoformat(),
        "timezone": departure.tzinfo.key,
        "load_lb": trip.load_lb,
        "interval_miles": trip.interval_miles,
        "recommended_route_id": ranked[0].route_id,
        "reason": explain_choice(ranked),
        "safe_to_travel": ranked[0].no_travel_miles == 0,
        "routes": plans,
    }


def locate(place: Place, field: str) -> Place:
    """Fill in the coordinates of a place that was typed rather than picked from the list."""
    if place.lat is not None and place.lon is not None:
        return place
    found = find_place(place.name)
    if found is None:
        raise ValidationError({field: f"No place in the US matches “{place.name}”."})
    return found


def localize_departure(departure: datetime, timezone: str) -> datetime:
    zone = ZoneInfo(timezone)
    if departure.tzinfo is None:
        departure = departure.replace(tzinfo=zone)
    departure = departure.astimezone(zone)

    now = datetime.now(zone)
    if departure < now - timedelta(hours=1):
        raise ValidationError({"departure": "Departure is in the past at the origin."})
    if departure > now + timedelta(days=MAX_DAYS_AHEAD):
        raise ValidationError(
            {"departure": f"Forecasts reach {MAX_DAYS_AHEAD} days ahead. Pick an earlier date."}
        )
    return departure


def place_checkpoints(route: Route, departure: datetime, interval: int) -> list[Checkpoint]:
    miles = checkpoint_miles(route.distance, interval)
    stretches = stretch_lengths(miles)
    checkpoints = []
    for mile, stretch in zip(miles, stretches, strict=True):
        point, seconds = route.at_mile(mile)
        eta = departure + timedelta(seconds=round(seconds))
        checkpoints.append(Checkpoint(mile, point, eta, stretch))
    return checkpoints


def checkpoint_miles(distance: float, interval: int) -> list[float]:
    """Every `interval` miles from the origin, and always the destination itself."""
    miles = [float(mile) for mile in range(0, int(distance) + 1, interval)]
    # Avoid two checkpoints on top of each other at the end of the trip.
    if len(miles) > 1 and distance - miles[-1] < 1:
        miles.pop()
    return [*miles, distance]


def stretch_lengths(miles: list[float]) -> list[float]:
    """Split the road between checkpoints, each taking the half nearest to it.

    The lengths always add up to the full distance.
    """
    borders = [miles[0], *((a + b) / 2 for a, b in zip(miles, miles[1:], strict=False)), miles[-1]]
    return [end - start for start, end in zip(borders, borders[1:], strict=False)]


def _forecasts_for(
    checkpoints: list[list[Checkpoint]], departure: datetime
) -> list[list[Forecast]]:
    """Fetch the weather for every route in one go, so shared roads are only asked for once."""
    last_arrival = max(stops[-1].eta for stops in checkpoints)
    end = max(last_arrival, departure + timedelta(hours=SLIDER_HOURS))
    points = [stop.point for stops in checkpoints for stop in stops]
    forecasts = iter(fetch_forecasts(points, departure, end))
    return [[next(forecasts) for _ in stops] for stops in checkpoints]


def _describe_route(
    route_id: str,
    route: Route,
    stops: list[Checkpoint],
    forecasts: list[Forecast],
    departure: datetime,
    load_lb: float,
) -> dict:
    geometry, path_indexes = _map_line(route, stops)
    checkpoints = [
        _checkpoint_json(stop, forecast, path_index, departure, load_lb)
        for stop, forecast, path_index in zip(stops, forecasts, path_indexes, strict=True)
    ]
    return {
        "id": route_id,
        "roads": route.roads,
        "distance_miles": round(route.distance, 1),
        "duration_minutes": round(route.duration / 60),
        "arrival": checkpoints[-1]["eta"],
        **summarize_risk(
            [(cp["risk"], stop.stretch_miles) for cp, stop in zip(checkpoints, stops, strict=True)]
        ),
        "geometry": geometry,
        "checkpoints": checkpoints,
    }


def summarize_risk(stretches: list[tuple[Risk, float]]) -> dict:
    """Miles at each dangerous level, and the average level weighted by miles (0 to 4)."""

    def miles_at(level: Risk) -> float:
        return round(sum(miles for risk, miles in stretches if risk == level), 1)

    total = sum(miles for _, miles in stretches)
    return {
        "no_travel_miles": miles_at(Risk.NO_TRAVEL),
        "severe_miles": miles_at(Risk.SEVERE),
        "high_miles": miles_at(Risk.HIGH),
        "average_risk": round(sum(risk * miles for risk, miles in stretches) / total, 2),
    }


def _map_line(route: Route, stops: list[Checkpoint]) -> tuple[list[Point], list[int]]:
    """A lighter line for the map, with the index of each checkpoint on it."""
    line = [stops[0].point]
    indexes = [0]
    position = 0
    for start, end in zip(stops, stops[1:], strict=False):
        section = [start.point]
        while position < len(route.miles) and route.miles[position] < end.mile:
            if route.miles[position] > start.mile:
                section.append(route.points[position])
            position += 1
        section.append(end.point)
        line += simplify(section, LINE_TOLERANCE_DEGREES)[1:]
        indexes.append(len(line) - 1)
    return [(round(lat, 5), round(lon, 5)) for lat, lon in line], indexes


def _checkpoint_json(
    stop: Checkpoint, forecast: Forecast, path_index: int, departure: datetime, load_lb: float
) -> dict:
    on_arrival = forecast.at(stop.eta)
    hourly = [forecast.at(departure + timedelta(hours=h)) for h in range(SLIDER_HOURS + 1)]
    return {
        "mile": round(stop.mile, 1),
        "lat": round(stop.point[0], 5),
        "lon": round(stop.point[1], 5),
        "path_index": path_index,
        "eta": stop.eta.astimezone(ZoneInfo(forecast.timezone)).isoformat(),
        "timezone": forecast.timezone,
        "wind_mph": on_arrival.wind_mph,
        "rain_in_hr": on_arrival.rain_in_hr,
        "snow_in_hr": on_arrival.snow_in_hr,
        "risk": checkpoint_risk(on_arrival, load_lb),
        # One value per hour after departure, for the forecast slider.
        "hourly": {
            "wind_mph": [hour.wind_mph for hour in hourly],
            "rain_in_hr": [hour.rain_in_hr for hour in hourly],
            "snow_in_hr": [hour.snow_in_hr for hour in hourly],
            "heat": [round(heat_value(hour, load_lb), 2) for hour in hourly],
        },
    }


def _score(plan: dict) -> RouteScore:
    return RouteScore(
        route_id=plan["id"],
        no_travel_miles=plan["no_travel_miles"],
        severe_miles=plan["severe_miles"],
        high_miles=plan["high_miles"],
        average_risk=plan["average_risk"],
        travel_minutes=plan["duration_minutes"],
    )


def _place_json(place: Place) -> dict:
    return {"name": place.name, "lat": place.lat, "lon": place.lon}
