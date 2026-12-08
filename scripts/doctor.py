"""Report which repository verification tier is ready to run.

This diagnostic uses only the Python standard library. It is read-only: it
installs nothing and makes only a short TCP connection attempt. Database
credentials and complete connection URLs are never displayed.
"""

from __future__ import annotations

import argparse
import os
import shutil
import socket
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

REPO_ROOT = Path(__file__).resolve().parents[1]
REQUIRED_MODULES = (
    "alembic",
    "defusedxml",
    "fastapi",
    "openpyxl",
    "psycopg",
    "pydantic",
    "pydantic_settings",
    "pytest",
    "sqlalchemy",
    "httpx2",
)
PROBE_TIMEOUT_SECONDS = 3


@dataclass(frozen=True)
class Check:
    name: str
    ready: bool
    detail: str


@dataclass(frozen=True)
class DatabaseTarget:
    host: str
    port: int


@dataclass(frozen=True)
class DoctorReport:
    tier1_checks: tuple[Check, ...]
    tier2_checks: tuple[Check, ...]

    @property
    def tier1_ready(self) -> bool:
        return all(check.ready for check in self.tier1_checks)

    @property
    def tier2_ready(self) -> bool:
        return self.tier1_ready and all(check.ready for check in self.tier2_checks)

    @property
    def highest_tier(self) -> int:
        if self.tier2_ready:
            return 2
        if self.tier1_ready:
            return 1
        return 0


def _read_env_file(path: Path) -> dict[str, str]:
    """Read simple KEY=VALUE entries without displaying their contents."""
    values: dict[str, str] = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return values
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip().strip("\"'")
        if key:
            values[key] = value
    return values


def _database_target(value: str | None) -> DatabaseTarget | None:
    """Extract only a database URL's host and port; never return credentials."""
    if not value:
        return None
    try:
        parsed = urlsplit(value)
        if parsed.scheme != "postgresql+psycopg" or not parsed.hostname:
            return None
        return DatabaseTarget(
            parsed.hostname,
            parsed.port if parsed.port is not None else 5432,
        )
    except ValueError:
        # Invalid URLs and ports may contain credentials. Do not return or log
        # the exception text or original value.
        return None


def _check_python_environment(root: Path) -> Check:
    """Check for Python 3.12 with the modules needed by the project checks."""
    candidates: list[str] = []
    project_python = root / "services" / "api" / ".venv" / "bin" / "python"
    if project_python.is_file():
        candidates.append(str(project_python))
    for name in ("python3.12", "python"):
        executable = shutil.which(name)
        if executable and executable not in candidates:
            candidates.append(executable)
    if sys.executable not in candidates:
        candidates.append(sys.executable)

    probe_code = (
        "import importlib.util, sys; "
        "missing = [name for name in "
        + repr(REQUIRED_MODULES)
        + " if importlib.util.find_spec(name) is None]; "
        "print(f'{sys.version_info.major}.{sys.version_info.minor}'); "
        "print(','.join(missing))"
    )
    saw_python312 = False
    for executable in candidates:
        try:
            result = subprocess.run(
                [executable, "-c", probe_code],
                capture_output=True,
                text=True,
                check=False,
                timeout=PROBE_TIMEOUT_SECONDS,
            )
        except (OSError, subprocess.TimeoutExpired):
            continue
        if result.returncode != 0:
            continue
        lines = result.stdout.splitlines()
        if not lines or lines[0] != "3.12":
            continue
        saw_python312 = True
        missing = lines[1].split(",") if len(lines) > 1 and lines[1] else []
        if not missing:
            return Check(
                "Python 3.12 project environment",
                True,
                "Python 3.12 and required test/type-check modules are available.",
            )

    if saw_python312:
        return Check(
            "Python 3.12 project environment",
            False,
            "Python 3.12 was found, but required project modules are missing; run make setup.",
        )
    return Check(
        "Python 3.12 project environment",
        False,
        "Python 3.12 was not found; install Python 3.12 and run make setup.",
    )


def _database_check(target: DatabaseTarget | None) -> Check:
    name = "Database TCP reachability"
    auth_note = "Authentication is verified by make migrate and the tests, not by make doctor."
    if target is None:
        return Check(
            name,
            False,
            "Database URL is missing or invalid; TCP reachability was not checked. " + auth_note,
        )
    try:
        with socket.create_connection((target.host, target.port), timeout=PROBE_TIMEOUT_SECONDS):
            pass
    except OSError:
        return Check(
            name,
            False,
            "not reachable (not authenticated); TCP connection failed. " + auth_note,
        )
    return Check(
        name,
        True,
        "reachable (not authenticated); TCP connection succeeded. " + auth_note,
    )


def _command_check(name: str, root: Path, which: Callable[[str], str | None]) -> Check:
    local_command = root / "services" / "api" / ".venv" / "bin" / name
    available = local_command.is_file() or which(name) is not None
    return Check(
        name,
        available,
        f"{name} is available." if available else f"{name} is not installed; run make setup.",
    )


def collect_report(
    root: Path = REPO_ROOT,
    environ: Mapping[str, str] | None = None,
    *,
    which: Callable[[str], str | None] = shutil.which,
    python_check: Callable[[Path], Check] = _check_python_environment,
    tcp_probe: Callable[[DatabaseTarget | None], Check] = _database_check,
) -> DoctorReport:
    """Collect read-only prerequisite checks; injectable probes keep tests offline."""
    environment = dict(os.environ if environ is None else environ)
    configured = _read_env_file(root / ".env")
    configured.update(environment)

    uv = which("uv")
    make = which("make")
    lockfile = (root / "services" / "api" / "uv.lock").is_file()
    tier1 = (
        Check("uv", uv is not None, "uv is available." if uv else "uv is not installed."),
        Check(
            "GNU Make",
            make is not None,
            "GNU Make is available." if make else "GNU Make is not installed.",
        ),
        _command_check("ruff", root, which),
        _command_check("mypy", root, which),
        Check(
            "Python lockfile",
            lockfile,
            "services/api/uv.lock is present." if lockfile else "services/api/uv.lock is missing.",
        ),
        python_check(root),
    )
    tier2 = (tcp_probe(_database_target(configured.get("DATABASE_URL"))),)
    return DoctorReport(tier1_checks=tier1, tier2_checks=tier2)


def render_report(report: DoctorReport) -> str:
    """Render one diagnostic line per prerequisite and the required final line."""
    lines: list[str] = []
    for check in (*report.tier1_checks, *report.tier2_checks):
        status = "READY" if check.ready else "NOT READY"
        lines.append(f"[{status}] {check.name}: {check.detail}")
    highest = "none" if report.highest_tier == 0 else str(report.highest_tier)
    lines.append(f"Highest ready tier: {highest}")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check local verification prerequisites.")
    parser.add_argument(
        "--require-tier",
        type=int,
        choices=(0, 1, 2),
        default=0,
        metavar="N",
        help="exit 2 unless the highest ready tier is at least N (default: 0)",
    )
    arguments = parser.parse_args(argv)
    report = collect_report()
    print(render_report(report))
    return 0 if report.highest_tier >= arguments.require_tier else 2


if __name__ == "__main__":
    raise SystemExit(main())
