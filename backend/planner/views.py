from dataclasses import asdict

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from planner import api_docs
from planner.clients.geocoding import suggest_cities
from planner.serializers import TripRequestSerializer
from planner.trip import plan_trip

MIN_SEARCH_LENGTH = 2
MAX_SEARCH_LENGTH = 80


class PlanRouteView(APIView):
    @api_docs.plan_route
    def post(self, request: Request) -> Response:
        serializer = TripRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(plan_trip(serializer.to_trip_request()))


class PlaceSearchView(APIView):
    @api_docs.search_places
    def get(self, request: Request) -> Response:
        text = request.query_params.get("q", "").strip()[:MAX_SEARCH_LENGTH]
        if len(text) < MIN_SEARCH_LENGTH:
            return Response([])
        return Response([asdict(place) for place in suggest_cities(text)])
