"""Jinja templates for the console, with autoescaping enabled unconditionally."""

from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from starlette.templating import Jinja2Templates

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"

_environment = Environment(
    loader=FileSystemLoader(TEMPLATE_DIR),
    autoescape=True,
)

templates = Jinja2Templates(env=_environment)
