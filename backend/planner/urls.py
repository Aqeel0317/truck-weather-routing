from django.urls import path

from planner.views import PlaceSearchView, PlanRouteView

urlpatterns = [
    path("places/", PlaceSearchView.as_view()),
    path("routes/plan/", PlanRouteView.as_view()),
]
