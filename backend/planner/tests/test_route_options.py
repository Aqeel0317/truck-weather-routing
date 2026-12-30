from unittest.mock import patch

from django.test import SimpleTestCase

from planner.clients.osrm import Route, _main_roads
from planner.exceptions import NoRouteFound
from planner.geo import distance_miles, simplify
from planner.route_options import find_route_options, remove_backtrack, shared_road

ORIGIN, DESTINATION = (40.0, -100.0), (40.0, -96.0)


def route_along(points, mph=60, roads="I 80"):
    miles = [0.0]
    for a, b in zip(points, points[1:], strict=False):
        miles.append(miles[-1] + distance_miles(a, b))
    return Route(points, miles, [mile / mph * 3600 for mile in miles], roads)


def arc(bulge, mph=60):
    """A route from ORIGIN to DESTINATION that swings north by `bulge` degrees."""
    points = [(40 + bulge * (1 - ((i - 100) / 100) ** 2), -100 + 4 * i / 200) for i in range(201)]
    return route_along(points, mph)


class FindRouteOptionsTests(SimpleTestCase):
    def test_uses_osrm_alternatives_when_there_are_enough(self):
        with patch("planner.route_options.fetch_routes") as fetch:
            fetch.return_value = [arc(0), arc(0.5), arc(-0.5)]
            routes = find_route_options(ORIGIN, DESTINATION)
        self.assertEqual(len(routes), 3)
        fetch.assert_called_once()

    def test_fills_up_with_detours_sorted_by_time(self):
        def fake_fetch(stops, alternatives=0):
            if len(stops) == 2:
                return [arc(0)]
            return [arc((stops[1][0] - 40), mph=58)]

        with patch("planner.route_options.fetch_routes", fake_fetch):
            routes = find_route_options(ORIGIN, DESTINATION)
        self.assertEqual(len(routes), 3)
        durations = [route.duration for route in routes]
        self.assertEqual(durations, sorted(durations))

    def test_returns_fewer_routes_rather_than_repeating_one(self):
        def fake_fetch(stops, alternatives=0):
            if len(stops) == 3 and stops[1][0] > 40:
                raise NoRouteFound()
            return [arc(0)]

        with patch("planner.route_options.fetch_routes", fake_fetch):
            self.assertEqual(len(find_route_options(ORIGIN, DESTINATION)), 1)


class BacktrackTests(SimpleTestCase):
    def test_cuts_a_side_trip_to_the_via_point(self):
        highway = [(40.0, -100 + i * 0.01) for i in range(101)]
        spur = [(40 + i * 0.01, -99.5) for i in range(1, 21)]
        with_spur = route_along([*highway[:51], *spur, *spur[-2::-1], *highway[50:]])

        cleaned = remove_backtrack(with_spur, via=spur[-1])

        self.assertAlmostEqual(cleaned.distance, route_along(highway).distance, places=1)
        self.assertEqual(max(lat for lat, _ in cleaned.points), 40.0)
        self.assertEqual(cleaned.miles, sorted(cleaned.miles))

    def test_leaves_a_clean_route_alone(self):
        route = arc(0.5)
        self.assertIs(remove_backtrack(route, via=route.points[100]), route)


class HelperTests(SimpleTestCase):
    def test_shared_road(self):
        self.assertEqual(shared_road(arc(0), arc(0)), 1)
        self.assertLess(shared_road(arc(0), arc(1)), 0.2)

    def test_simplify_keeps_corners_only(self):
        line = [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2)]
        self.assertEqual(simplify(line, 0.01), [(0, 0), (0, 2), (2, 2)])

    def test_road_names_use_the_longest_roads_in_driving_order(self):
        steps = [
            {"name": "Main Street", "distance": 500},
            {"name": "", "ref": "US 87; I 25", "distance": 90_000},
            {"name": "", "distance": 300},
            {"name": "Yellowstone Highway", "ref": "WY 59", "distance": 40_000},
            {"name": "", "ref": "I 90", "distance": 60_000},
            {"name": "", "ref": "I 90 Expr", "distance": 50_000},
        ]
        self.assertEqual(_main_roads(steps), "I 25, WY 59, I 90")
