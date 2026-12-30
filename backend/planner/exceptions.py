from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler


class ServiceUnavailable(APIException):
    """A routing, geocoding or weather provider failed or refused the request."""

    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_code = "service_unavailable"


class NoRouteFound(APIException):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_detail = "No road route was found between these two places."
    default_code = "no_route"


def handle_api_error(error: Exception, context: dict) -> Response | None:
    """Give every error the same shape: a readable `detail`, plus `fields` for form errors."""
    response = exception_handler(error, context)
    if response is None:
        return None

    if isinstance(error, ValidationError) and isinstance(response.data, dict):
        fields = {name: _first_message(messages) for name, messages in response.data.items()}
        response.data = {"detail": next(iter(fields.values())), "fields": fields}
    return response


def _first_message(messages) -> str:
    while isinstance(messages, (list, dict)):
        messages = next(iter(messages.values() if isinstance(messages, dict) else messages))
    return str(messages)
