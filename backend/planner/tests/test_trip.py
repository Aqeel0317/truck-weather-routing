from datetime import UTC, datetime, timedelta

from django.test import SimpleTestCase
from rest_framework.exceptions import ValidationError

from planner.clients.osrm import Route
from planner.risk import Risk
from planner.trip import (
    checkpoint_miles,
    localize_departure,
    place_checkpoints,
    stretch_lengths,
    summarize_risk,
)


class CheckpointTests(SimpleTestCase):
    def test_every_interval_plus_the_destination(self):
        self.assertEqual(checkpoint_miles(112.4, 50), [0, 50, 100, 112.4])
        self.assertEqual(checkpoint_miles(30, 10), [0, 10, 20, 30])

    def test_no_double_checkpoint_at_the_end(self):
        self.assertEqual(checkpoint_miles(100.3, 50), [0, 50, 100.3])

    def test_trip_shorter_than_the_interval(self):
        self.assertEqual(checkpoint_miles(8.5, 25), [0, 8.5])

    def test_stretches_cover_the_whole_distance(self):
        self.assertEqual(stretch_lengths([0, 50, 100, 112]), [25, 50, 31, 6])

    def test_eta_follows_the_speed_of_each_part_of_the_route(self):
        # 60 miles in the first hour, then 60 miles in two hours.
        route = Route([(40, -90), (41, -90), (42, -90)], [0, 60, 120], [0, 3600, 10800], "I 80")
        departure = datetime(2030, 1, 1, 8, tzinfo=UTC)

        checkpoints = place_checkpoints(route, departure, 50)

        self.assertEqual([cp.mile for cp in checkpoints], [0, 50, 100, 120])
        minutes = [(cp.eta - departure) / timedelta(minutes=1) for cp in checkpoints]
        self.assertEqual(minutes, [0, 50, 140, 180])
        self.assertAlmostEqual(checkpoints[1].point[0], 40 + 50 / 60)


class SummarizeRiskTests(SimpleTestCase):
    def test_miles_and_weighted_average(self):
        summary = summarize_risk(
            [(Risk.LOW, 25), (Risk.HIGH, 50), (Risk.SEVERE, 15), (Risk.NO_TRAVEL, 10)]
        )
        self.assertEqual(
            summary,
            {
                "no_travel_miles": 10,
                "severe_miles": 15,
                "high_miles": 50,
                "average_risk": 1.85,
            },
        )


class DepartureTests(SimpleTestCase):
    def test_time_without_zone_is_local_to_the_origin(self):
        tomorrow = datetime.now().replace(hour=8, minute=0) + timedelta(days=2)
        departure = localize_departure(tomorrow, "America/Denver")
        self.assertEqual((departure.hour, departure.tzinfo.key), (8, "America/Denver"))

    def test_rejects_the_past_and_the_far_future(self):
        for days in (-2, 30):
            with self.subTest(days=days), self.assertRaises(ValidationError):
                localize_departure(datetime.now(UTC) + timedelta(days=days), "America/Denver")
