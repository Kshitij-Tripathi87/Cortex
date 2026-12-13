"""Async in-process API client used by server-rendered console handlers."""

from collections.abc import Mapping
from typing import Any

from httpx2 import ASGITransport, AsyncClient, Response
from starlette.types import ASGIApp


class InProcessAPIError(RuntimeError):
    """A safe, stable error for a failed in-process API request."""


class InProcessAPIClient:
    """Send API requests through ASGI without opening a network connection."""

    def __init__(
        self,
        app: ASGIApp,
        bearer_token: str,
        *,
        base_url: str = "http://nexus.internal",
    ) -> None:
        if not bearer_token or not bearer_token.strip():
            raise ValueError("A bearer token is required.")
        self._authorization = f"Bearer {bearer_token}"
        self._client = AsyncClient(
            transport=ASGITransport(app=app),
            base_url=base_url,
            follow_redirects=False,
            trust_env=False,
        )

    async def request(
        self,
        method: str,
        url: str,
        *,
        headers: Mapping[str, str] | None = None,
        **kwargs: Any,
    ) -> Response:
        """Return the API response, replacing transport failures with a safe error."""
        request_headers = dict(headers or {})
        # A caller-supplied header can never override the verified server-side token.
        request_headers["Authorization"] = self._authorization
        try:
            return await self._client.request(method, url, headers=request_headers, **kwargs)
        except Exception:
            # ASGI application exceptions may contain submitted values or secrets.
            raise InProcessAPIError("The in-process API is unavailable.") from None

    async def aclose(self) -> None:
        """Close the underlying async client and ASGI transport."""
        await self._client.aclose()
