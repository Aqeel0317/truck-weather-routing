"""Finds three route options for a trip.

OSRM often has only one or two alternatives for a long trip. The missing ones are found by
routing through a point to the side of the fastest route, which pushes the trip on to a
different highway.
"""

import logging
from concurrent.futures import ThreadPoolExecutor

from planner.clients.osrm import Route, fetch_routes, remove_section, sample_every
from planner.exceptions import NoRouteFound, ServiceUnavailable
from planner.geo import Point, distance_miles, offset_sideways

logger = logging.getLogger(__name__)

ROUTE_COUNT = 3

# How far to the side to look, as a share of the trip distance.
SIDE_STEPS = (0.12, 0.2, 0.3)

MAX_EXTRA_TIME = 1.4  # ignore detours that take 40% longer than the fastest route
MAX_SHARED_ROAD = 0.8  # ignore detours that mostly repeat a route we already have

BACKTRACK_WINDOW_MILES = 80
BACKTRACK_GAP_MILES = 0.15


def find_route_options(origin: Point, destination: Point) -> list[Route]:
    routes = fetch_routes([origin, destination], alternatives=ROUTE_COUNT)[:ROUTE_COUNT]
    if len(routes) < ROUTE_COUNT:
        routes = _add_detours(routes, origin, destination)
    return sorted(routes, key=lambda route: route.duration)


def _add_detours(routes: list[Route], origin: Point, destination: Point) -> list[Route]:
    routes = list(routes)
    fastest = min(routes, key=lambda route: route.duration)
    middle, _ = fastest.at_mile(fastest.distance / 2)

    for step in SIDE_STEPS:
        sides = [
            offset_sideways(middle, origin, destination, direction * step * fastest.distance)
            for direction in (1, -1)
        ]
        with ThreadPoolExecutor(max_workers=2) as pool:
            found = pool.map(lambda via: _route_through(origin, via, destination), sides)

        for route in sorted(filter(None, found), key=lambda route: route.duration):
            too_slow = route.duration > fastest.duration * MAX_EXTRA_TIME
            if too_slow or any(shared_road(route, r) > MAX_SHARED_ROAD for r in routes):
                continue
            routes.append(route)
            if len(routes) == ROUTE_COUNT:
                return routes
    return routes


def _route_through(origin: Point, via: Point, destination: Point) -> Route | None:
    try:
        route = fetch_routes([origin, via, destination])[0]
    except (NoRouteFound, ServiceUnavailable) as error:
        # A side point can land in a lake or the sea. The trip still has its other routes.
        logger.info("No detour through %s: %s", via, error)
        return None
    return remove_backtrack(route, via)


def remove_backtrack(route: Route, via: Point) -> Route:
    """Cut the out-and-back stretch a side point causes when it is away from the highway.

    Such a route leaves the highway, reaches the point and returns to the same place. We look
    for the earliest spot before the point that the route passes again after it.
    """
    turn = min(range(len(route.points)), key=lambda i: distance_miles(route.points[i], via))
    window = [
        i
        for i, mile in enumerate(route.miles)
        if abs(mile - route.miles[turn]) <= BACKTRACK_WINDOW_MILES
    ]

    passed_again: dict[tuple[int, int], int] = {}
    for i in window:
        if i > turn:
            passed_again[_cell(route.points[i])] = i

    for i in window:
        if i >= turn:
            break
        matches = [
            passed_again[cell]
            for cell in _nearby_cells(route.points[i])
            if cell in passed_again
            and distance_miles(route.points[i], route.points[passed_again[cell]])
            <= BACKTRACK_GAP_MILES
        ]
        if matches:
            return remove_section(route, i, max(matches))
    return route


def shared_road(route: Route, other: Route) -> float:
    """Share of a route, from 0 to 1, that runs along the other one."""
    cells = {_cell(point, 0.02) for point in sample_every(other, 0.5)}
    samples = sample_every(route, 2)
    shared = sum(1 for point in samples if not cells.isdisjoint(_nearby_cells(point, 0.02)))
    return shared / len(samples)


def _cell(point: Point, size: float = 0.003) -> tuple[int, int]:
    return round(point[0] / size), round(point[1] / size)


def _nearby_cells(point: Point, size: float = 0.003) -> list[tuple[int, int]]:
    row, column = _cell(point, size)
    return [(row + dy, column + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
