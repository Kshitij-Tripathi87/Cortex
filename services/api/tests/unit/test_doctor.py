"""Tests for the dependency-light local verification diagnostic."""

from pathlib import Path

import doctor
import pytest


def _env() -> dict[str, str]:
    return {
        "DATABASE_URL": "postgresql+psycopg://user:secret@127.0.0.1:5432/cortex_nexus",
        "TEST_DATABASE_URL": "postgresql+psycopg://user:other@127.0.0.1:5433/cortex_nexus_test",
    }


def _successful_tcp(label: str, target: doctor.DatabaseTarget | None) -> doctor.Check:
    assert target is not None
    return doctor.Check(label, True, "reachable")


def _ready_python(root: Path) -> doctor.Check:
    return doctor.Check("Python", True, "ready")


def _project_with_lockfile(root: Path) -> None:
    api_dir = root / "services" / "api"
    api_dir.mkdir(parents=True)
    (api_dir / "uv.lock").touch()


def test_database_target_extracts_only_safe_connection_details() -> None:
    target = doctor._database_target(
        "postgresql+psycopg://alice:secret@example.test:5544/procurement_test"
    )

    assert target == doctor.DatabaseTarget("example.test", 5544, "procurement_test")
    assert doctor._database_target("not a URL") is None
    assert doctor._database_target("postgresql+psycopg://user:pw@host:bad/db") is None


def test_collect_report_marks_both_tiers_ready_when_prerequisites_exist(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _project_with_lockfile(tmp_path)
    monkeypatch.setattr(doctor, "_check_python_environment", _ready_python)

    report = doctor.collect_report(
        root=tmp_path,
        environ=_env(),
        which=lambda name: f"/usr/bin/{name}",
        tcp_probe=_successful_tcp,
    )

    assert report.tier1_ready
    assert report.tier2_ready
    assert "Highest ready tier: 2" in doctor.render_report(report)


def test_incomplete_database_prerequisites_leave_tier_one_available(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _project_with_lockfile(tmp_path)
    monkeypatch.setattr(doctor, "_check_python_environment", _ready_python)

    report = doctor.collect_report(
        root=tmp_path,
        environ={
            "DATABASE_URL": "postgresql+psycopg://user:password@127.0.0.1:5432/dev",
            "TEST_DATABASE_URL": "postgresql+psycopg://user:password@127.0.0.1:5432/dev",
        },
        which=lambda name: f"/usr/bin/{name}",
        tcp_probe=lambda label, target: doctor.Check(label, False, "not reachable"),
    )

    assert report.tier1_ready
    assert not report.tier2_ready
    rendered = doctor.render_report(report)
    assert "Highest ready tier: 1" in rendered
    assert "password" not in rendered


def test_missing_uv_reports_no_ready_tier(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _project_with_lockfile(tmp_path)
    monkeypatch.setattr(doctor, "_check_python_environment", _ready_python)

    report = doctor.collect_report(
        root=tmp_path,
        environ=_env(),
        which=lambda name: None if name == "uv" else f"/usr/bin/{name}",
        tcp_probe=_successful_tcp,
    )

    assert not report.tier1_ready
    assert not report.tier2_ready
    assert "Highest ready tier: none" in doctor.render_report(report)
