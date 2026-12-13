"""Security and rendering tests for the server-rendered console scaffold."""

import hashlib
import re
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urlsplit

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from starlette.testclient import TestClient
from starlette.types import ASGIApp, Receive, Scope, Send

from app.console.csrf import CSRF_HEADER, CSRFSession, issue_csrf_token, validate_csrf_request
from app.console.router import CONSOLE_DIR, STATIC_DIR, ConsoleRoute
from app.console.router import router as console_router
from app.console.security import ConsoleSecurityApp
from app.console.templates import templates
from app.core.request_context import RequestContextMiddleware

TEMPLATE_DIR = CONSOLE_DIR / "templates"
EXPECTED_CONSOLE_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
        "font-src 'self'; connect-src 'self'; form-action 'self'; frame-ancestors 'none'; "
        "base-uri 'none'; object-src 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "Cache-Control": "no-store",
}
HOSTILE_TEXT = '<script>alert("x")</script><img src=x onerror=alert(1)> {{ 7 * 7 }}'


class _InlineMarkupScanner(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.violations: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {name.lower(): value for name, value in attrs}
        if tag.lower() == "style":
            self.violations.append("style element")
        if tag.lower() == "script" and "src" not in attributes:
            self.violations.append("inline script")
        if "style" in attributes:
            self.violations.append("style attribute")


class _MemorySession:
    def __init__(self) -> None:
        self._token: str | None = None

    def get_csrf_token(self) -> str | None:
        return self._token

    def set_csrf_token(self, token: str) -> None:
        self._token = token


class _UnhandledFrameworkErrorMiddleware:
    """Raise outside request-context handling to exercise Starlette's 500 path."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope.get("path") == "/console/_test/framework-500":
            raise RuntimeError("do-not-render-framework-secret")
        await self.app(scope, receive, send)


def _test_app() -> FastAPI:
    app = ConsoleSecurityApp()
    app.mount("/console/static", StaticFiles(directory=str(STATIC_DIR)), name="console-static")

    probes = APIRouter(route_class=ConsoleRoute)

    @probes.get("/_test/401", include_in_schema=False)
    async def unauthorized() -> None:
        raise HTTPException(status_code=401)

    @probes.get("/_test/403", include_in_schema=False)
    async def forbidden() -> None:
        raise HTTPException(status_code=403)

    @probes.get("/_test/422", include_in_schema=False)
    async def invalid(value: int) -> int:
        return value

    @probes.get("/_test/500", include_in_schema=False)
    async def failed() -> None:
        raise RuntimeError("do-not-render-this-secret")

    @probes.get("/_test/escape", response_class=HTMLResponse, include_in_schema=False)
    async def escaped(request: Request) -> HTMLResponse:
        return templates.TemplateResponse(
            request=request,
            name="partials/empty_state.html",
            context={"request": request, "title": HOSTILE_TEXT, "message": HOSTILE_TEXT},
        )

    app.include_router(probes, prefix="/console")
    app.include_router(console_router, prefix="/console")
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(_UnhandledFrameworkErrorMiddleware)
    return app


def _assert_security_headers(response: Any) -> None:
    for name, expected in EXPECTED_CONSOLE_HEADERS.items():
        assert response.headers[name] == expected


def _assert_no_inline_markup(html: str) -> None:
    parser = _InlineMarkupScanner()
    parser.feed(html)
    assert parser.violations == []


def test_scaffold_and_console_errors_have_exact_security_headers() -> None:
    with TestClient(_test_app(), raise_server_exceptions=False) as client:
        root_redirect = client.get("/console", follow_redirects=False)
        responses = [
            client.get("/console/"),
            client.get("/console/static/htmx.min.js"),
            client.get("/console/_test/401", follow_redirects=False),
            client.get("/console/_test/403"),
            client.get("/console/does-not-exist"),
            client.get("/console/_test/422"),
            client.get("/console/_test/500"),
            client.get("/console/_test/framework-500"),
        ]
        _assert_security_headers(root_redirect)
        for response in responses:
            _assert_security_headers(response)

        assert root_redirect.status_code == 307
        assert urlsplit(root_redirect.headers["location"]).path == "/console/"
        assert responses[0].status_code == 200
        assert "Cortex" in responses[0].text
        assert "No console data loaded yet" in responses[0].text
        assert 'data-role-gating="server-side"' in responses[0].text
        assert responses[1].status_code == 200
        assert responses[2].status_code == 303
        assert responses[2].headers["location"] == "/console/login"
        assert responses[3].status_code == 403
        assert responses[4].status_code == 404
        assert responses[5].status_code == 422
        assert responses[6].status_code == 500
        assert "do-not-render-this-secret" not in responses[6].text
        assert responses[6].headers["X-Request-ID"] in responses[6].text
        assert responses[7].status_code == 500
        assert "do-not-render-framework-secret" not in responses[7].text


def test_security_middleware_does_not_change_non_console_responses() -> None:
    with TestClient(_test_app()) as client:
        response = client.get("/outside-console")
    assert response.status_code == 404
    assert "Content-Security-Policy" not in response.headers


def test_rendered_pages_have_no_inline_script_or_style() -> None:
    with TestClient(_test_app()) as client:
        for path in (
            "/console/",
            "/console/_test/403",
            "/console/does-not-exist",
            "/console/_test/422",
            "/console/_test/500",
        ):
            response = client.get(path)
            _assert_no_inline_markup(response.text)


def test_jinja_autoescapes_hostile_template_values() -> None:
    with TestClient(_test_app()) as client:
        response = client.get("/console/_test/escape")

    assert response.status_code == 200
    assert "&lt;script&gt;" in response.text
    assert "&lt;img" in response.text
    assert "<script>" not in response.text
    assert "<img" not in response.text
    assert "{{ 7 * 7 }}" in response.text


def test_templates_contain_no_escape_bypass() -> None:
    template_text = "\n".join(path.read_text() for path in TEMPLATE_DIR.rglob("*.html"))
    assert re.search(r"\|\s*safe\b", template_text, flags=re.IGNORECASE) is None
    assert re.search(r"\bMarkup\b", template_text) is None
    assert re.search(r"autoescape\s*=\s*false", template_text, flags=re.IGNORECASE) is None


def test_csrf_tokens_are_per_session_and_stable_within_a_session() -> None:
    first_session = _MemorySession()
    second_session = _MemorySession()

    first_token = issue_csrf_token(first_session)
    assert issue_csrf_token(first_session) == first_token
    assert issue_csrf_token(second_session) != first_token
    assert len(first_token) >= 32


def _request(method: str, headers: dict[str, str]) -> Request:
    encoded_headers = [(name.lower().encode(), value.encode()) for name, value in headers.items()]
    return Request(
        {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": method,
            "scheme": "https",
            "path": "/console/change",
            "raw_path": b"/console/change",
            "query_string": b"",
            "root_path": "",
            "headers": encoded_headers,
            "server": ("console.example", 443),
            "client": ("127.0.0.1", 12345),
        }
    )


def test_csrf_requires_token_and_same_origin_signal() -> None:
    session: CSRFSession = _MemorySession()
    token = issue_csrf_token(session)
    base_headers = {"host": "console.example", CSRF_HEADER: token}

    assert validate_csrf_request(
        _request("POST", {**base_headers, "origin": "https://console.example"}), session
    )
    assert validate_csrf_request(
        _request("POST", {**base_headers, "sec-fetch-site": "same-origin"}), session
    )
    assert not validate_csrf_request(
        _request("POST", {"host": "console.example", "origin": "https://console.example"}),
        session,
    )
    assert not validate_csrf_request(
        _request(
            "POST",
            {**base_headers, "X-CSRF-Token": "wrong", "origin": "https://console.example"},
        ),
        session,
    )
    assert not validate_csrf_request(
        _request("POST", {**base_headers, "origin": "https://attacker.example"}), session
    )
    assert not validate_csrf_request(
        _request(
            "POST",
            {
                **base_headers,
                "origin": "https://console.example",
                "sec-fetch-site": "cross-site",
            },
        ),
        session,
    )
    assert validate_csrf_request(_request("GET", {"host": "console.example"}), session)


def test_vendored_htmx_matches_its_checksum_and_sri() -> None:
    asset = STATIC_DIR / "htmx.min.js"
    checksum_file = STATIC_DIR / "htmx.sha256"
    expected = checksum_file.read_text().split()[0]

    assert hashlib.sha256(asset.read_bytes()).hexdigest() == expected
    assert expected == "d6fdc75f204e6bdefa99b69bf1e6d4ac69b8a364f77929f45c13476b4000f717"
    rendered = templates.env.get_template("base.html").render()
    assert (
        'integrity="sha512-YdHy6FzjD4qoyI/yWGIbsKnJHe98r96np9XeYp3ovFL+0sNP/NbDrYlSLDr5a6Ndi5sRi9GgJj+suE7yLeUMNQ=="'
        in rendered
    )
