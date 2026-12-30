"""Text and examples for the API page at /docs/."""

from datetime import datetime, timedelta

from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
    inline_serializer,
)
from rest_framework import serializers

from planner.serializers import PLACE_SCHEMA, TripRequestSerializer

TRIP = {
    "origin": "Cheyenne, WY",
    "destination": "Billings, MT",
    "departure": "2026-12-31T08:00",
    "load": 45000,
    "interval": 10,
}

# Shortened to one route with one checkpoint and three of its 49 hours.
PLAN = {
    "origin": {"name": "Cheyenne, Wyoming", "lat": 41.13998, "lon": -104.82025},
    "destination": {"name": "Billings, Montana", "lat": 45.78329, "lon": -108.50069},
    "departure": "2026-12-31T08:00:00-07:00",
    "timezone": "America/Denver",
    "load_lb": 45000,
    "interval_miles": 10,
    "recommended_route_id": "B",
    "reason": "0 Severe miles, against 10 on Route A, the fastest. Takes 36 min longer.",
    "safe_to_travel": True,
    "routes": [
        {
            "id": "B",
            "roads": "I 25, WY 59, I 90",
            "distance_miles": 472.9,
            "duration_minutes": 481,
            "arrival": "2026-12-31T16:01:18-07:00",
            "no_travel_miles": 0,
            "severe_miles": 0,
            "high_miles": 0,
            "average_risk": 0.04,
            "geometry": [[41.13976, -104.82011]],
            "checkpoints": [
                {
                    "mile": 0,
                    "lat": 41.13976,
                    "lon": -104.82011,
                    "path_index": 0,
                    "eta": "2026-12-31T08:00:00-07:00",
                    "timezone": "America/Denver",
                    "wind_mph": 6.7,
                    "rain_in_hr": 0,
                    "snow_in_hr": 0,
                    "risk": 0,
                    "hourly": {
                        "wind_mph": [6.7, 4.3, 2.5],
                        "rain_in_hr": [0, 0, 0],
                        "snow_in_hr": [0, 0, 0],
                        "heat": [0.27, 0.17, 0.1],
                    },
                }
            ],
        }
    ],
}


ERROR = inline_serializer(
    "Error",
    {
        "detail": serializers.CharField(),
        "fields": serializers.DictField(child=serializers.CharField(), required=False),
    },
)


def _error(description: str) -> OpenApiResponse:
    return OpenApiResponse(ERROR, description=description)


plan_route = extend_schema(
    summary="Plan a trip",
    description=(
        "Finds up to three routes, reads the forecast for the hour the truck reaches each "
        "checkpoint, applies the load rules and recommends a route.\n\n"
        "A place is a name, or a name with coordinates. A departure without a time zone means "
        "local time at the origin, up to 10 days ahead. The load is in pounds."
    ),
    request={"application/json": TripRequestSerializer},
    examples=[OpenApiExample("Cheyenne to Billings", TRIP, request_only=True)],
    responses={
        200: OpenApiResponse({"type": "object", "example": PLAN}, description="The trip plan"),
        400: _error("A field is wrong, or a place was not found"),
        422: _error("No road connects the two places"),
        503: _error("A routing, geocoding or weather service failed"),
    },
)

search_places = extend_schema(
    summary="Suggest US cities",
    parameters=[
        OpenApiParameter(
            "q",
            str,
            description="At least 2 letters",
            examples=[
                OpenApiExample("City", "denver"),
                OpenApiExample("City and state", "springfield, il"),
            ],
        )
    ],
    responses={
        200: OpenApiResponse(
            {"type": "array", "items": PLACE_SCHEMA}, description="Up to 6 cities"
        ),
        503: _error("The place search is not available"),
    },
)


def use_tomorrow(result: dict, **kwargs) -> dict:
    """Keep the example trip in the future, so it can be sent as it is."""
    departure = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%dT08:00")
    body = result["paths"]["/api/routes/plan/"]["post"]["requestBody"]
    for example in body["content"]["application/json"]["examples"].values():
        example["value"] = {**example["value"], "departure": departure}
    return result
