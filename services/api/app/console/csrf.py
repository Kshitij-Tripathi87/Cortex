"""Per-session CSRF tokens for unsafe console requests."""

import hmac
import secrets
from typing import Protocol
from urllib.parse import urlsplit

from starlette.requests import Request

CSRF_HEADER = "X-CSRF-Token"
_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


class CSRFSession(Protocol):
    """The small session-store interface needed by the CSRF helper."""

    def get_csrf_token(self) -> str | None: ...

    def set_csrf_token(self, token: str) -> None: ...


def issue_csrf_token(session: CSRFSession) -> str:
    """Return the stable random token associated with one server-side session."""
    token = session.get_csrf_token()
    if not token:
        token = secrets.token_urlsafe(32)
        session.set_csrf_token(token)
    return token


def validate_csrf_request(request: Request, session: CSRFSession) -> bool:
    """Validate the token and same-origin signal for an unsafe request.

    A later session implementation can satisfy :class:`CSRFSession` without
    coupling this check to the storage mechanism. Safe methods do not need a
    token; every other method needs both the session token and an origin signal.
    """
    if request.method.upper() in _SAFE_METHODS:
        return True

    expected = session.get_csrf_token()
    presented = request.headers.get(CSRF_HEADER)
    if not expected or not presented or not hmac.compare_digest(expected, presented):
        return False

    return _has_same_origin_signal(request)


def _has_same_origin_signal(request: Request) -> bool:
    origin_header = request.headers.get("origin")
    fetch_site = request.headers.get("sec-fetch-site")

    origin_ok = False
    if origin_header is not None:
        expected_origin = _request_origin(request)
        supplied_origin = _parse_origin(origin_header)
        if expected_origin is None or supplied_origin != expected_origin:
            return False
        origin_ok = True

    site_ok = False
    if fetch_site is not None:
        if fetch_site.strip().lower() != "same-origin":
            return False
        site_ok = True

    return origin_ok or site_ok


def _request_origin(request: Request) -> tuple[str, str, int] | None:
    host = request.headers.get("host")
    if host is None:
        return None
    return _parse_origin(f"{request.url.scheme}://{host}")


def _parse_origin(value: str) -> tuple[str, str, int] | None:
    try:
        parsed = urlsplit(value)
        scheme = parsed.scheme.lower()
        hostname = parsed.hostname
        port = parsed.port
    except ValueError:
        return None

    if (
        scheme not in {"http", "https"}
        or not parsed.netloc
        or hostname is None
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path != ""
        or parsed.query
        or parsed.fragment
    ):
        return None

    if port is None:
        port = 443 if scheme == "https" else 80
    if not 1 <= port <= 65_535:
        return None
    return scheme, hostname.casefold(), port
