"""Tests for the in-process ASGI API client."""

import asyncio

import pytest
from fastapi import FastAPI, Request
from starlette.types import Receive, Scope, Send

from app.console.client import InProcessAPIClient, InProcessAPIError


def test_client_sends_the_server_side_bearer_token() -> None:
    application = FastAPI()

    @application.get("/token")
    async def token(request: Request) -> dict[str, str | None]:
        return {"authorization": request.headers.get("authorization")}

    async def request() -> str | None:
        client = InProcessAPIClient(application, "verified-token")
        try:
            response = await client.request(
                "GET",
                "/token",
                headers={"Authorization": "Bearer caller-controlled"},
            )
            return response.json()["authorization"]
        finally:
            await client.aclose()

    assert asyncio.run(request()) == "Bearer verified-token"


def test_client_wraps_unreachable_application_without_leaking_details() -> None:
    async def broken_app(scope: Scope, receive: Receive, send: Send) -> None:
        raise RuntimeError("secret-token-and-source-row")

    async def request() -> None:
        client = InProcessAPIClient(broken_app, "verified-token")
        try:
            await client.request("GET", "/unreachable")
        finally:
            await client.aclose()

    with pytest.raises(InProcessAPIError, match="The in-process API is unavailable") as error:
        asyncio.run(request())
    assert "secret-token-and-source-row" not in str(error.value)
