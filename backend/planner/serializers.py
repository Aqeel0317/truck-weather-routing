from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from planner.clients.geocoding import Place
from planner.trip import TripRequest

PLACE_SCHEMA = {
    "type": "object",
    "required": ["name"],
    "properties": {
        "name": {"type": "string"},
        "lat": {"type": "number"},
        "lon": {"type": "number"},
    },
}


@extend_schema_field({"oneOf": [{"type": "string"}, PLACE_SCHEMA]})
class PlaceField(serializers.Field):
    """A place name on its own, or an object with a name and coordinates."""

    default_error_messages = {
        "invalid": "Enter a city or address.",
        "coordinates": "The coordinates are not valid.",
    }

    def to_internal_value(self, data) -> Place:
        if isinstance(data, str):
            data = {"name": data}
        name = data.get("name") if isinstance(data, dict) else None
        if not isinstance(name, str) or not 2 <= len(name.strip()) <= 120:
            self.fail("invalid")

        lat, lon = data.get("lat"), data.get("lon")
        if lat is None and lon is None:
            return Place(name.strip())
        try:
            lat, lon = float(lat), float(lon)
        except (TypeError, ValueError):
            self.fail("coordinates")
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            self.fail("coordinates")
        return Place(name.strip(), lat, lon)


class DepartureField(serializers.DateTimeField):
    """Keeps a time without a zone as it is, because it means local time at the origin."""

    def enforce_timezone(self, value):
        return value


class TripRequestSerializer(serializers.Serializer):
    origin = PlaceField()
    destination = PlaceField()
    departure = DepartureField(
        error_messages={"invalid": "Enter the departure as a date and time."}
    )
    load = serializers.FloatField(
        min_value=0,
        max_value=200_000,
        error_messages={
            "invalid": "Enter the load weight in pounds.",
            "min_value": "Load weight cannot be negative.",
            "max_value": "Load weight cannot be more than 200,000 lb.",
        },
    )
    interval = serializers.ChoiceField(choices=[10, 25, 50], default=25)

    def to_trip_request(self) -> TripRequest:
        data = self.validated_data
        return TripRequest(
            origin=data["origin"],
            destination=data["destination"],
            departure=data["departure"],
            load_lb=data["load"],
            interval_miles=data["interval"],
        )
