from datetime import datetime, timedelta
from unittest.mock import patch

import requests
from django.core.cache import cache
from django.test import SimpleTestCase
from rest_framework.test import APIClient

from planner.clients.open_meteo import Forecast
from planner.tests.test_route_options import DESTINATION, ORIGIN, arc

URL = "/api/routes/plan/"


def forecasts_by_latitude(points, start, end):
    """Severe wind north of 40.2 degrees, calm everywhere else."""
    first_hour = int(start.timestamp()) // 3600 * 3600
    return [
        Forecast(first_hour, "America/Chicago", [50 if lat > 40.2 else 5] * 60, [0] * 60, [0] * 60)
        for lat, _ in points
    ]


class PlanRouteApiTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        departure = datetime.now() + timedelta(days=2)
        self.trip = {
            "origin": {"name": "Start", "lat": ORIGIN[0], "lon": ORIGIN[1]},
            "destination": {"name": "End", "lat": DESTINATION[0], "lon": DESTINATION[1]},
            "departure": departure.strftime("%Y-%m-%dT%H:%M"),
            "load": 25_000,
            "interval": 25,
        }

    def post(self, **changes):
        return self.client.post(URL, {**self.trip, **changes}, format="json")

    def plan(self, **changes):
        with (
            patch("planner.trip.fetch_timezone", return_value="America/Chicago"),
            patch("planner.trip.fetch_forecasts", forecasts_by_latitude),
            patch(
                "planner.trip.find_route_options",
                return_value=[arc(0.6, mph=70), arc(0, mph=60), arc(-0.6, mph=60)],
            ),
        ):
            return self.post(**changes)

    def test_recommends_the_calm_route_over_the_fast_one(self):
        response = self.plan()
        self.assertEqual(response.status_code, 200)
        plan = response.json()
        self.assertEqual(plan["recommended_route_id"], "B")
        self.assertTrue(plan["safe_to_travel"])
        self.assertGreater(plan["routes"][0]["severe_miles"], 0)
        self.assertEqual(plan["routes"][0]["no_travel_miles"], 0)

    def test_heavier_load_turns_severe_miles_into_no_travel(self):
        fast_route = self.plan(load=35_000).json()["routes"][0]
        self.assertEqual(fast_route["severe_miles"], 0)
        self.assertGreater(fast_route["no_travel_miles"], 0)

    def test_checkpoints_carry_the_whole_slider_range(self):
        route = self.plan().json()["routes"][0]
        for checkpoint in route["checkpoints"]:
            self.assertEqual({len(v) for v in checkpoint["hourly"].values()}, {49})
            on_line = route["geometry"][checkpoint["path_index"]]
            self.assertEqual(on_line, [checkpoint["lat"], checkpoint["lon"]])
        self.assertEqual(route["checkpoints"][-1]["path_index"], len(route["geometry"]) - 1)

    def test_form_errors_name_the_field(self):
        for field, value in (("load", -5), ("interval", 33), ("departure", "soon"), ("origin", "")):
            with self.subTest(field=field):
                response = self.post(**{field: value})
                self.assertEqual(response.status_code, 400)
                self.assertEqual(list(response.json()["fields"]), [field])
                self.assertEqual(response.json()["detail"], response.json()["fields"][field])

    def test_provider_failure_becomes_a_readable_503(self):
        with patch("planner.clients.http._session.get", side_effect=requests.ConnectionError):
            response = self.post()
        self.assertEqual(response.status_code, 503)
        self.assertIn("did not respond", response.json()["detail"])

    def test_unknown_place(self):
        with patch("planner.trip.find_place", return_value=None):
            response = self.post(origin="Nowhereville")
        self.assertEqual(response.status_code, 400)
        self.assertIn("Nowhereville", response.json()["fields"]["origin"])
