import logging

import requests
from django.conf import settings
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from planner.exceptions import ServiceUnavailable

logger = logging.getLogger(__name__)

CONNECT_TIMEOUT = 6
READ_TIMEOUT = 25


def _build_session() -> requests.Session:
    session = requests.Session()
    session.headers["User-Agent"] = settings.HTTP_USER_AGENT
    retries = Retry(
        total=2, backoff_factor=0.5, status_forcelist=(502, 503, 504), raise_on_status=False
    )
    session.mount("https://", HTTPAdapter(max_retries=retries, pool_maxsize=10))
    return session


_session = _build_session()


def get(service: str, url: str, params: dict) -> requests.Response:
    """GET from a provider. 4xx answers are returned, because only the caller can read them."""
    try:
        response = _session.get(url, params=params, timeout=(CONNECT_TIMEOUT, READ_TIMEOUT))
    except requests.RequestException as error:
        logger.warning("%s request failed: %s", service, error)
        raise ServiceUnavailable(f"The {service} did not respond. Please try again.") from error

    if response.status_code == 429:
        logger.warning("%s rate limit reached", service)
        raise ServiceUnavailable(
            f"The free {service} has reached its request limit. "
            "Wait a minute, or use a wider checkpoint interval."
        )
    if response.status_code >= 500:
        logger.warning("%s returned %s", service, response.status_code)
        raise ServiceUnavailable(f"The {service} is having problems. Please try again shortly.")
    return response
