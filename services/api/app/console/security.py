"""Console-only browser security headers."""

from fastapi import FastAPI
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

CONTENT_SECURITY_POLICY = (
    "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
    "font-src 'self'; connect-src 'self'; form-action 'self'; frame-ancestors 'none'; "
    "base-uri 'none'; object-src 'none'"
)

CONSOLE_SECURITY_HEADERS = {
    "Content-Security-Policy": CONTENT_SECURITY_POLICY,
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "Cache-Control": "no-store",
}


def is_console_path(path: str) -> bool:
    """Match the console root and its children, but not similarly named routes."""
    return path == "/console" or path.startswith("/console/")


class ConsoleSecurityMiddleware:
    """Apply console headers around the wrapped ASGI application."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not is_console_path(scope.get("path", "")):
            await self.app(scope, receive, send)
            return

        async def send_with_console_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for name, value in CONSOLE_SECURITY_HEADERS.items():
                    headers[name] = value
            await send(message)

        await self.app(scope, receive, send_with_console_headers)


class ConsoleSecurityApp(FastAPI):
    """FastAPI that wraps even Starlette's framework-generated responses.

    Starlette's ``ServerErrorMiddleware`` is outside ordinary user middleware.
    Wrapping the complete middleware stack here ensures its fallback 500 gets
    the same headers as responses produced by the application's own layers.
    """

    def build_middleware_stack(self) -> ASGIApp:
        """Build Starlette's stack, then put the console header wrapper outside it."""
        return ConsoleSecurityMiddleware(super().build_middleware_stack())
