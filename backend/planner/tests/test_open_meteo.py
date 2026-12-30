from datetime import UTC, datetime, timedelta
from unittest.mock import patch

from django.core.cache import cache
from django.test import SimpleTestCase

from planner.clients import open_meteo
from planner.clients.open_meteo import fetch_forecasts
from planner.exceptions import ServiceUnavailable

START = datetime(2030, 1, 1, tzinfo=UTC)


def location(**hourly):
    times = [int(START.timestamp()) + 3600 * i for i in range(4)]
    values = {
        "wind_speed_10m": [10, 20, 30, 40],
        "rain": [0, 0.1, 0.2, 0.3],
        "showers": [0, 0.05, 0, 0],
        "snowfall": [0, 1, 2, 3],
    }
    return {"timezone": "America/Chicago", "hourly": {"time": times, **values, **hourly}}


class ForecastTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def fetch(self, body, points=((41.0, -90.0),)):
        with patch.object(open_meteo, "_request", return_value=body) as request:
            forecasts = fetch_forecasts(list(points), START, START + timedelta(hours=3))
        return forecasts, request

    def test_reads_the_hour_that_contains_the_eta(self):
        [forecast], _ = self.fetch(location())
        weather = forecast.at(START + timedelta(minutes=50))
        # Rain and snow totals are stamped at the end of their hour, wind at the start.
        self.assertEqual((weather.wind_mph, weather.rain_in_hr, weather.snow_in_hr), (10, 0.15, 1))

    def test_missing_values_are_an_error_and_not_calm_weather(self):
        [forecast], _ = self.fetch(location(wind_speed_10m=[10, None, 30, 40]))
        with self.assertRaises(ServiceUnavailable):
            forecast.at(START + timedelta(hours=1))
        with self.assertRaises(ServiceUnavailable):
            forecast.at(START + timedelta(days=9))

    def test_near_points_share_a_forecast_and_repeat_calls_use_the_cache(self):
        points = [(41.0, -90.0), (41.01, -90.01), (45.0, -100.0)]
        forecasts, request = self.fetch([location(), location()], points)
        self.assertEqual(len(forecasts), 3)
        self.assertEqual(request.call_args.args[0]["latitude"], "41.0,45.0")

        _, second_request = self.fetch(None, points)
        second_request.assert_not_called()
