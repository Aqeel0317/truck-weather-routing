from unittest.mock import Mock, patch

from django.core.cache import cache
from django.test import SimpleTestCase

from planner.clients.geocoding import suggest_cities


def town(name, state, county=None, lat=35.0):
    return {
        "name": name,
        "admin1": state,
        "admin2": county,
        "latitude": lat,
        "longitude": -106.0,
        "feature_code": "PPL",
    }


class SuggestCitiesTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def suggest(self, text, *results):
        response = Mock(ok=True, json=lambda: {"results": list(results)})
        with patch("planner.clients.http.get", return_value=response):
            return suggest_cities(text)

    def test_same_name_in_one_state_shows_the_county(self):
        places = self.suggest(
            "chica",
            town("Chicago", "Illinois", "Cook"),
            town("Chical", "New Mexico", "Valencia", lat=34.87),
            town("Chical", "New Mexico", "Sandoval", lat=35.34),
        )
        self.assertEqual(
            [(place.name, place.lat) for place in places],
            [
                ("Chicago, Illinois", 35.0),
                ("Chical, New Mexico (Valencia)", 34.87),
                ("Chical, New Mexico (Sandoval)", 35.34),
            ],
        )

    def test_same_name_in_two_states_needs_no_county(self):
        places = self.suggest(
            "springfield",
            town("Springfield", "Missouri", "Greene"),
            town("Springfield", "Illinois", "Sangamon"),
        )
        self.assertEqual(
            [place.name for place in places], ["Springfield, Missouri", "Springfield, Illinois"]
        )

    def test_lists_an_identical_place_once(self):
        places = self.suggest(
            "chical",
            town("Chical", "New Mexico", "Valencia", lat=34.87),
            town("Chical", "New Mexico", "Valencia", lat=34.88),
        )
        self.assertEqual([place.lat for place in places], [34.87])
