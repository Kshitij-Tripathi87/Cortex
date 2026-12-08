"""The direct workbook comparison utility is disabled unless explicitly opted in."""

import importlib.util
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import Mock

import pytest

REPOSITORY_ROOT = Path(__file__).resolve().parents[4]
SCRIPT_PATH = REPOSITORY_ROOT / "scripts" / "compare_workbooks.py"
MODULE_NAME = "cortex_compare_workbooks_under_test"
OPT_IN = "CORTEX_ALLOW_UNSAFE_WORKBOOK_TOOLS"


def import_script_by_path() -> Any:
    spec = importlib.util.spec_from_file_location(MODULE_NAME, SCRIPT_PATH)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("value", [None, "", "true", "0", "01", "yes"])
def test_missing_or_non_one_opt_in_exits_before_reading_or_loading_reader(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
    value: str | None,
) -> None:
    workbook = tmp_path / "customer.xlsx"
    workbook.write_bytes(b"must not be read")
    module = import_script_by_path()
    reader = SimpleNamespace(read_xlsx=Mock())
    load_runtime = Mock(return_value=(Mock(), reader, object(), Exception, lambda value: False))
    monkeypatch.setattr(module, "_load_runtime", load_runtime)
    read_bytes = Mock(side_effect=AssertionError("workbook was read before the opt-in"))
    monkeypatch.setattr(Path, "read_bytes", read_bytes)
    if value is None:
        monkeypatch.delenv(OPT_IN, raising=False)
    else:
        monkeypatch.setenv(OPT_IN, value)

    result = module.main(str(tmp_path))

    assert result == 2
    assert module.OPT_IN_MESSAGE in capsys.readouterr().err
    load_runtime.assert_not_called()
    reader.read_xlsx.assert_not_called()
    read_bytes.assert_not_called()


def test_exact_opt_in_warns_then_proceeds_with_reader_mock(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    (tmp_path / "self-created.xlsx").write_bytes(b"fake workbook bytes")
    module = import_script_by_path()
    sheet = SimpleNamespace(
        title="Sheet1",
        iter_rows=lambda values_only: iter([("Code",), ("P1",)]),
    )
    parsed = SimpleNamespace(
        header_row_number=1,
        rows=[SimpleNamespace(row_number=2, raw_data={"Code": "P1"})],
    )
    reader = SimpleNamespace(
        _json_cell=lambda value: value,
        read_xlsx=Mock(return_value=parsed),
    )
    load_workbook = Mock(return_value=SimpleNamespace(worksheets=[sheet]))
    load_runtime = Mock(
        return_value=(load_workbook, reader, object(), Exception, lambda value: value in (None, ""))
    )
    monkeypatch.setattr(module, "_load_runtime", load_runtime)
    monkeypatch.setenv(OPT_IN, "1")

    result = module.main(str(tmp_path))

    captured = capsys.readouterr()
    assert result == 0
    assert module.UNSAFE_WARNING in captured.err
    assert "1 worksheet(s) identical cell by cell" in captured.out
    load_workbook.assert_called_once()
    reader.read_xlsx.assert_called_once()
