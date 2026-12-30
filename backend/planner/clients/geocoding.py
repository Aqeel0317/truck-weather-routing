"""Place lookup.

City suggestions come from Open-Meteo's geocoder, because Nominatim's usage policy does not
allow autocomplete. Nominatim resolves free text when the driver did not pick a suggestion.
"""

from collections import Counter
from dataclasses import dataclass

from django.conf import settings
from django.core.cache import cache

from planner.clients import http
from planner.exceptions import ServiceUnavailable
from planner.geo import Point

CACHE_SECONDS = 7 * 24 * 3600
MAX_SUGGESTIONS = 6


@dataclass(frozen=True)
class Place:
    name: str
    lat: float | None = None
    lon: float | None = None

    @property
    def point(self) -> Point:
        return self.lat, self.lon


def suggest_cities(text: str) -> list[Place]:
    text = " ".join(text.lower().split())
    # The search matches on the city alone, so "denver, co" has to lose its state.
    city, _, state = (part.strip() for part in text.partition(","))

    key = f"cities:{text}".replace(" ", "_")
    if (cached := cache.get(key)) is not None:
        return cached

    response = http.get(
        "place search",
        settings.PLACE_SEARCH_URL,
        {"name": city, "count": 30 if state else 10, "countryCode": "US"},
    )
    if not response.ok:
        raise ServiceUnavailable("The place search is not available right now.")

    cities = [
        result
        for result in response.json().get("results", [])
        # GeoNames codes for populated places all start with PPL; the rest are peaks, lakes...
        if result.get("feature_code", "").startswith("PPL")
    ]
    if state:
        cities = [c for c in cities if _matches_state(c.get("admin1", ""), state)]

    places = _name_places(cities)[:MAX_SUGGESTIONS]
    cache.set(key, places, CACHE_SECONDS)
    return places


def find_place(text: str) -> Place | None:
    """Best Nominatim match for an address or place name, or None."""
    text = " ".join(text.split())
    key = f"place:{text.lower()}".replace(" ", "_")
    if cached := cache.get(key):
        return cached

    response = http.get(
        "address lookup",
        f"{settings.NOMINATIM_URL}/search",
        {"q": text, "format": "jsonv2", "limit": 1, "countrycodes": "us"},
    )
    if not response.ok:
        raise ServiceUnavailable("The address lookup is not available right now.")

    results = response.json()
    if not results:
        return None

    match = results[0]
    name = match["display_name"].removesuffix(", United States")
    place = Place(name, float(match["lat"]), float(match["lon"]))
    cache.set(key, place, CACHE_SECONDS)
    return place


def _name_places(cities: list[dict]) -> list[Place]:
    """Add the county where two towns in one state share a name, so a driver can tell them apart."""
    name_counts = Counter(_city_name(city) for city in cities)
    places = {}
    for city in cities:
        name = _city_name(city)
        if name_counts[name] > 1 and city.get("admin2"):
            name = f"{name} ({city['admin2']})"
        places.setdefault(name, Place(name, city["latitude"], city["longitude"]))
    return list(places.values())


def _city_name(city: dict) -> str:
    name = city["name"].removesuffix(" Metropolitan Area")
    return f"{name}, {city['admin1']}" if city.get("admin1") else name


def _matches_state(state: str, typed: str) -> bool:
    return state.lower().startswith(typed) or STATE_CODES.get(typed) == state


STATE_CODES = {
    "al": "Alabama", "ak": "Alaska", "az": "Arizona", "ar": "Arkansas", "ca": "California",
    "co": "Colorado", "ct": "Connecticut", "de": "Delaware", "dc": "District of Columbia",
    "fl": "Florida", "ga": "Georgia", "hi": "Hawaii", "id": "Idaho", "il": "Illinois",
    "in": "Indiana", "ia": "Iowa", "ks": "Kansas", "ky": "Kentucky", "la": "Louisiana",
    "me": "Maine", "md": "Maryland", "ma": "Massachusetts", "mi": "Michigan", "mn": "Minnesota",
    "ms": "Mississippi", "mo": "Missouri", "mt": "Montana", "ne": "Nebraska", "nv": "Nevada",
    "nh": "New Hampshire", "nj": "New Jersey", "nm": "New Mexico", "ny": "New York",
    "nc": "North Carolina", "nd": "North Dakota", "oh": "Ohio", "ok": "Oklahoma", "or": "Oregon",
    "pa": "Pennsylvania", "ri": "Rhode Island", "sc": "South Carolina", "sd": "South Dakota",
    "tn": "Tennessee", "tx": "Texas", "ut": "Utah", "vt": "Vermont", "va": "Virginia",
    "wa": "Washington", "wv": "West Virginia", "wi": "Wisconsin", "wy": "Wyoming",
}  # fmt: skip
