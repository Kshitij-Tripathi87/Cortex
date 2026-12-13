"""Read-only scaffold routes for the pilot console."""

from collections.abc import Callable, Coroutine
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Request
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import HTMLResponse, Response

from app.console.errors import render_console_error
from app.console.templates import templates

CONSOLE_DIR = Path(__file__).resolve().parent
STATIC_DIR = CONSOLE_DIR / "static"


class ConsoleRoute(APIRoute):
    """Translate route failures to generic, escaped console pages."""

    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        original_handler = super().get_route_handler()

        async def handle_console_request(request: Request) -> Response:
            try:
                return await original_handler(request)
            except StarletteHTTPException as exc:
                return render_console_error(request, exc.status_code)
            except RequestValidationError:
                return render_console_error(request, 422)
            except Exception:
                return render_console_error(request, 500)

        return handle_console_request


router = APIRouter(route_class=ConsoleRoute)


@router.get("/", response_class=HTMLResponse, include_in_schema=False)
async def scaffold(request: Request) -> Response:
    """Render the empty console shell; data and authentication arrive later."""
    return templates.TemplateResponse(
        request=request,
        name="scaffold.html",
        context={
            "request": request,
            "page_title": "Console scaffold",
            "title": "No console data loaded yet",
            "message": "Sign-in and data views arrive in later console stories.",
            "navigation_items": [
                {
                    "label": "Overview",
                    "href": "/console/",
                    "required_roles": (),
                    "visible": True,
                    "active": True,
                }
            ],
        },
    )


@router.api_route(
    "/{path:path}",
    methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    include_in_schema=False,
)
async def console_not_found(request: Request, path: str) -> Response:
    """Return the console's HTML 404 for paths not handled by a shipped page."""
    _ = path
    return render_console_error(request, 404)
