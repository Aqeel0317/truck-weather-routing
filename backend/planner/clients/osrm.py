"""OSRM routing. Returns routes with the travel time and distance at every point."""

from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass
from itertools import accumulate

from django.conf import settings
from django.core.cache import cache

from planner.clients import http
from planner.exceptions import NoRouteFound, ServiceUnavailable
from planner.geo import Point, interpolate

CACHE_SECONDS = 6 * 3600
METERS_PER_MILE = 1609.344

MAX_ROAD_NAMES = 3
MIN_ROAD_SHARE = 0.05  # a road must cover this much of the trip to be named


@dataclass(frozen=True)
class Route:
    points: list[Point]
    miles: list[float]  # distance from the origin at each point
    seconds: list[float]  # driving time from the origin at each point
    roads: str

    @property
    def distance(self) -> float:
        return self.miles[-1]

    @property
    def duration(self) -> float:
        return self.seconds[-1]

    def at_mile(self, mile: float) -> tuple[Point, float]:
        """Position and driving time after a number of miles."""
        after = min(bisect_right(self.miles, mile), len(self.miles) - 1)
        before = max(after - 1, 0)
        step = self.miles[after] - self.miles[before]
        fraction = min((mile - self.miles[before]) / step, 1) if step else 1
        seconds = self.seconds[before] + fraction * (self.seconds[after] - self.seconds[before])
        return interpolate(self.points[before], self.points[after], fraction), seconds


def fetch_routes(stops: list[Point], alternatives: int = 0) -> list[Route]:
    path = ";".join(f"{lon:.5f},{lat:.5f}" for lat, lon in stops)
    key = f"routes:{path}:{alternatives}"
    if cached := cache.get(key):
        return cached

    response = http.get(
        "routing service",
        f"{settings.OSRM_URL}/route/v1/driving/{path}",
        {
            "alternatives": alternatives or "false",
            "overview": "full",
            "geometries": "geojson",
            "annotations": "duration,distance",
            "steps": "true",  # needed for the road names
        },
    )
    body = response.json()
    if body.get("code") in ("NoRoute", "NoSegment"):
        raise NoRouteFound()
    if body.get("code") != "Ok":
        raise ServiceUnavailable("The routing service could not plan this trip.")

    routes = [_parse_route(raw) for raw in body["routes"]]
    cache.set(key, routes, CACHE_SECONDS)
    return routes


def _parse_route(raw: dict) -> Route:
    annotations = [leg["annotation"] for leg in raw["legs"]]
    meters = [step for annotation in annotations for step in annotation["distance"]]
    seconds = [step for annotation in annotations for step in annotation["duration"]]
    return Route(
        points=[(lat, lon) for lon, lat in raw["geometry"]["coordinates"]],
        miles=[total / METERS_PER_MILE for total in accumulate(meters, initial=0.0)],
        seconds=list(accumulate(seconds, initial=0.0)),
        roads=_main_roads([step for leg in raw["legs"] for step in leg["steps"]]),
    )


def _main_roads(steps: list[dict]) -> str:
    """The three roads that cover most of the trip, in driving order, such as "I 80, I 76"."""
    meters: dict[str, float] = defaultdict(float)
    for step in steps:
        meters[_road_name(step)] += step["distance"]
    meters.pop("", None)

    longest = sorted(meters, key=lambda road: meters[road], reverse=True)[:MAX_ROAD_NAMES]
    shortest_allowed = MIN_ROAD_SHARE * sum(meters.values())
    return ", ".join(
        road for road in meters if road in longest and meters[road] >= shortest_allowed
    )


def _road_name(step: dict) -> str:
    """Prefer the number on the sign. A road can have several, such as "US 87; I 25"."""
    numbers = [number.strip() for number in step.get("ref", "").split(";")]
    interstate = next((number for number in numbers if number.startswith("I ")), None)
    if interstate:
        # Express lanes ("I 80 Expr") are the same road to a driver.
        return " ".join(interstate.split()[:2])
    return numbers[0] or step.get("name", "")


def remove_section(route: Route, first: int, last: int) -> Route:
    """Drop everything between two points of a route and close the gap."""
    miles_cut = route.miles[last] - route.miles[first]
    seconds_cut = route.seconds[last] - route.seconds[first]
    return Route(
        points=route.points[: first + 1] + route.points[last + 1 :],
        miles=route.miles[: first + 1] + [m - miles_cut for m in route.miles[last + 1 :]],
        seconds=route.seconds[: first + 1] + [s - seconds_cut for s in route.seconds[last + 1 :]],
        roads=route.roads,
    )


def sample_every(route: Route, miles: float) -> list[Point]:
    count = int(route.distance / miles) + 1
    return [route.at_mile(i * miles)[0] for i in range(count)]
