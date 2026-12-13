"""HTML error responses for the console's browser-facing routes."""

from fastapi import Request
from fastapi.responses import RedirectResponse
from starlette.responses import Response

from app.console.templates import templates
from app.core.request_context import current_request_id, new_request_id

_LOGIN_PATH = "/console/login"


def render_console_error(request: Request, status_code: int) -> Response:
    """Render a fixed, non-sensitive error page or redirect to sign-in.

    Exception text and API response details are deliberately not copied into
    an HTML response. The only dynamic value on a 5xx page is the server-side
    request id.
    """
    if status_code == 401:
        return RedirectResponse(url=_LOGIN_PATH, status_code=303)

    template_by_status = {
        403: "errors/forbidden.html",
        404: "errors/not_found.html",
        422: "errors/unprocessable.html",
    }
    template_name = template_by_status.get(status_code)
    if template_name is None:
        template_name = "errors/server_error.html" if status_code >= 500 else "errors/generic.html"

    return templates.TemplateResponse(
        request=request,
        name=template_name,
        context={"request": request, "request_id": _request_id(request)},
        status_code=status_code,
    )


def _request_id(request: Request) -> str:
    state = request.scope.get("state", {})
    request_id = state.get("request_id") if isinstance(state, dict) else None
    if isinstance(request_id, str) and request_id:
        return request_id
    return current_request_id() or new_request_id()
