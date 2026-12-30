from django.urls import include, path
from django.views.generic import RedirectView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("", RedirectView.as_view(url="/docs/")),
    path("docs/", SpectacularSwaggerView.as_view(), name="docs"),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/", include("planner.urls")),
]
