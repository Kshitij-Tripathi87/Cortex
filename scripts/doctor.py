"""Report which repository verification tier is ready to run.

This diagnostic intentionally uses only the Python standard library so it can
run before the project environment or databases are installed. It never
prints a database URL, username, password, or `.env` value.
"""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

REPO_ROOT = Path(__file__).resolve().parents[1]
REQUIRED_MODULES = ("pytest", "mypy", "fastapi", "sqlalchemy", "httpx2")
PROBE_TIMEOUT_SECONDS = 3


@dataclass(frozen=True, slots=True)
class Check:
    name: str
    ready: bool
    detail: str


@dataclass(frozen=True, slots=True)
class DatabaseTarget:
    host: str
    port: int
    database: str


@dataclass(frozen=True, slots=True)
class DoctorReport:
    tier1_checks: tuple[Check, ...]
    tier2_checks: tuple[Check, ...]

    @property
    def tier1_ready(self) -> bool:
        return all(check.ready for check in self.tier1_checks)

    @property
    def tier2_ready(self) -> bool:
        return self.tier1_ready and all(check.ready for check in self.tier2_checks)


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
    if not value:
        return None
    try:
        parsed = urlsplit(value)
        if parsed.scheme != "postgresql+psycopg" or not parsed.hostname or not parsed.path:
            return None
        port = parsed.port or 5432
        database = parsed.path.lstrip("/")
        if not database or "/" in database:
            return None
        return DatabaseTarget(parsed.hostname, port, database)
    except ValueError:
        # Invalid ports and URLs are reported as configuration problems, never
        # with the original value (which may contain credentials).
        return None


def _check_python_environment(root: Path) -> Check:
    """Find a ready Python 3.12 project environment without installing anything."""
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
        missing = lines[1].split(",") if len(lines) > 1 and lines[1] else []
        if missing:
            return Check(
                "Python 3.12 project dependencies",
                False,
                "Python 3.12 was found, but the locked project environment is incomplete; "
                "run make setup.",
            )
        return Check(
            "Python 3.12 project dependencies",
            True,
            "Python 3.12 and required test/type-check modules are available.",
        )

    return Check(
        "Python 3.12 project dependencies",
        False,
        "Python 3.12 with the locked project dependencies was not found; install Python 3.12 "
        "and run make setup.",
    )


def _tcp_check(label: str, target: DatabaseTarget | None) -> Check:
    if target is None:
        return Check(
            label,
            False,
            "Database URL is missing or invalid; check .env.example and .env.",
        )
    try:
        with socket.create_connection(
            (target.host, target.port), timeout=PROBE_TIMEOUT_SECONDS
        ):
            pass
    except OSError:
        return Check(
            label,
            False,
            f"TCP connection to {target.host}:{target.port} failed; "
            "start the local databases with make db-up.",
        )
    return Check(
        label,
        True,
        f"TCP connection to {target.host}:{target.port} succeeded (database/schema not verified).",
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
    tcp_probe: Callable[[str, DatabaseTarget | None], Check] = _tcp_check,
) -> DoctorReport:
    """Collect prerequisite checks; injectable probes keep unit tests offline."""
    environment = dict(os.environ if environ is None else environ)
    configured = _read_env_file(root / ".env")
    configured.update(environment)

    uv = which("uv")
    make = which("make")
    lockfile = (root / "services" / "api" / "uv.lock").is_file()
    tier1 = (
        Check(
            "uv",
            uv is not None,
            "uv is available." if uv else "uv is not installed; install uv.",
        ),
        Check(
            "GNU Make",
            make is not None,
            "make is available." if make else "GNU Make is not installed.",
        ),
        _command_check("ruff", root, which),
        _command_check("mypy", root, which),
        Check(
            "Python lockfile",
            lockfile,
            "services/api/uv.lock is present." if lockfile else "services/api/uv.lock is missing.",
        ),
        _check_python_environment(root),
    )

    dev_target = _database_target(configured.get("DATABASE_URL"))
    test_target = _database_target(configured.get("TEST_DATABASE_URL"))
    test_name_ok = test_target is not None and test_target.database.endswith("_test")
    distinct = (
        dev_target is not None
        and test_target is not None
        and (dev_target.host, dev_target.port, dev_target.database)
        != (test_target.host, test_target.port, test_target.database)
    )
    tier2 = (
        Check(
            "Dedicated test database",
            test_name_ok and distinct,
            "TEST_DATABASE_URL names a distinct database ending in _test."
            if test_name_ok and distinct
            else "TEST_DATABASE_URL must name a database ending in _test and differ "
            "from DATABASE_URL.",
        ),
        tcp_probe("Development database", dev_target),
        tcp_probe("Test database", test_target),
    )
    return DoctorReport(tier1_checks=tier1, tier2_checks=tier2)


def render_report(report: DoctorReport) -> str:
    lines = ["Cortex verification readiness", ""]
    for title, ready, checks in (
        (
            "Tier 1 — lint, format-check, typecheck, unit tests",
            report.tier1_ready,
            report.tier1_checks,
        ),
        (
            "Tier 2 — API/integration tests, openapi-check, make verify",
            report.tier2_ready,
            report.tier2_checks,
        ),
    ):
        lines.append(f"{title}: {'READY' if ready else 'NOT READY'}")
        for check in checks:
            lines.append(f"  [{'OK' if check.ready else 'MISSING'}] {check.name}: {check.detail}")
        lines.append("")
    lines.append(
        "Note: Tier 2 checks TCP reachability only; migrations and test behavior are verified "
        "by the actual commands/CI."
    )
    highest_tier = "2" if report.tier2_ready else "1" if report.tier1_ready else "none"
    lines.append(f"Highest ready tier: {highest_tier}")
    return "\n".join(lines)


def main() -> int:
    report = collect_report()
    print(render_report(report))
    # A doctor run is diagnostic: missing tools are reported, not an error in
    # the doctor's own execution. CI gates still fail on their real checks.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
