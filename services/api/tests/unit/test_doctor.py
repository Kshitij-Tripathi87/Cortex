"""Tests for the dependency-light local verification diagnostic."""

import importlib.util
import sys
from contextlib import nullcontext
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[4]
DOCTOR_PATH = REPO_ROOT / "scripts" / "doctor.py"
_SPEC = importlib.util.spec_from_file_location("cortex_doctor", DOCTOR_PATH)
assert _SPEC is not None
assert _SPEC.loader is not None

doctor = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = doctor
_SPEC.loader.exec_module(doctor)


def _env(database_url: str | None = None) -> dict[str, str]:
    return {
        "DATABASE_URL": database_url
        or "postgresql+psycopg://alice:secret@127.0.0.1:5432/cortex_nexus",
    }


def _ready_python(root: Path) -> doctor.Check:
    return doctor.Check("Python 3.12 project environment", True, "Python 3.12 modules ready")


def _missing_python(root: Path) -> doctor.Check:
    return doctor.Check("Python 3.12 project environment", False, "Python 3.12 not found")


def _ready_database(target: doctor.DatabaseTarget | None) -> doctor.Check:
    assert target == doctor.DatabaseTarget("127.0.0.1", 5432)
    return doctor.Check(
        "Database TCP reachability",
        True,
        "reachable (not authenticated); TCP connection succeeded. "
        "Authentication is verified by make migrate and the tests, not by make doctor.",
    )


def _missing_database(target: doctor.DatabaseTarget | None) -> doctor.Check:
    return doctor.Check(
        "Database TCP reachability",
        False,
        "not reachable (not authenticated); TCP connection failed.",
    )


def _project_with_lockfile(root: Path) -> None:
    api_dir = root / "services" / "api"
    api_dir.mkdir(parents=True)
    (api_dir / "uv.lock").touch()


def _all_commands(name: str) -> str:
    return f"/usr/bin/{name}"


def test_ready_scenario_and_report_format_are_mocked(tmp_path: Path) -> None:
    _project_with_lockfile(tmp_path)
    report = doctor.collect_report(
        root=tmp_path,
        environ=_env(),
        which=_all_commands,
        python_check=_ready_python,
        tcp_probe=_ready_database,
    )

    assert report.highest_tier == 2
    lines = doctor.render_report(report).splitlines()
    assert lines[-1] == "Highest ready tier: 2"
    assert all(": " in line for line in lines[:-1])
    assert any("reachable (not authenticated)" in line for line in lines)
    assert any("authentication is verified" in line.lower() for line in lines)


def test_incomplete_prerequisites_are_mocked_and_report_none(tmp_path: Path) -> None:
    report = doctor.collect_report(
        root=tmp_path,
        environ={},
        which=lambda name: None,
        python_check=_missing_python,
        tcp_probe=_missing_database,
    )

    assert report.highest_tier == 0
    assert "Highest ready tier: none" in doctor.render_report(report)
    assert not report.tier1_ready
    assert not report.tier2_ready


def test_require_tier_returns_zero_when_requested_tier_is_ready(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ready = doctor.DoctorReport(
        tier1_checks=(_ready_python(Path(".")),),
        tier2_checks=(_ready_database(doctor.DatabaseTarget("127.0.0.1", 5432)),),
    )
    monkeypatch.setattr(doctor, "collect_report", lambda: ready)

    assert doctor.main(["--require-tier", "2"]) == 0
    assert "Highest ready tier: 2" in capsys.readouterr().out


def test_require_tier_returns_two_when_requested_tier_is_not_ready(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    incomplete = doctor.DoctorReport(
        tier1_checks=(_missing_python(Path(".")),),
        tier2_checks=(_missing_database(None),),
    )
    monkeypatch.setattr(doctor, "collect_report", lambda: incomplete)

    assert doctor.main(["--require-tier", "1"]) == 2
    assert "Highest ready tier: none" in capsys.readouterr().out


def test_require_tier_zero_succeeds_even_when_no_prerequisite_is_ready(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    incomplete = doctor.DoctorReport(
        tier1_checks=(_missing_python(Path(".")),),
        tier2_checks=(_missing_database(None),),
    )
    monkeypatch.setattr(doctor, "collect_report", lambda: incomplete)

    assert doctor.main([]) == 0


def test_database_credentials_are_redacted_even_on_invalid_and_failed_paths(
    tmp_path: Path,
) -> None:
    _project_with_lockfile(tmp_path)
    secret_url = "postgresql+psycopg://alice:super-secret@db.example.invalid:6543/cortex"
    failed = doctor.collect_report(
        root=tmp_path,
        environ=_env(secret_url),
        which=lambda name: None,
        python_check=_missing_python,
        tcp_probe=lambda target: doctor.Check(
            "Database TCP reachability", False, "not reachable (not authenticated); failed"
        ),
    )
    failed_output = doctor.render_report(failed)
    assert "alice" not in failed_output
    assert "super-secret" not in failed_output
    assert secret_url not in failed_output

    invalid = doctor.collect_report(
        root=tmp_path,
        environ=_env("postgresql+psycopg://alice:super-secret@db.example.invalid:bad/cortex"),
        which=lambda name: None,
        python_check=_missing_python,
        tcp_probe=doctor._database_check,
    )
    invalid_output = doctor.render_report(invalid)
    assert "alice" not in invalid_output
    assert "super-secret" not in invalid_output


def test_database_line_uses_reachability_not_authentication_wording(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(doctor.socket, "create_connection", lambda *args, **kwargs: nullcontext())
    check = doctor._database_check(doctor.DatabaseTarget("db.example.invalid", 5432))
    assert "reachable (not authenticated)" in check.detail
    assert (
        "Authentication is verified by make migrate and the tests, not by make doctor."
        in check.detail
    )
