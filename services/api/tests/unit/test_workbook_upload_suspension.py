"""The ingestion service rejects workbook uploads before invoking a reader."""

from typing import Any, cast
from uuid import uuid4

import pytest
from sqlalchemy.orm import Session

from app.core.errors import UnsupportedFileError
from app.models.enums import IngestionEntityType
from app.services import ingestion_service


def test_service_rejects_a_csv_named_zip_workbook_before_any_reader(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def unexpected(*args: Any, **kwargs: Any) -> None:
        pytest.fail("a suspended workbook reached a reader")

    monkeypatch.setattr(ingestion_service.readers, "read_csv", unexpected)
    monkeypatch.setattr(ingestion_service.readers, "read_xlsx", unexpected)
    upload = ingestion_service.UploadedFile(
        filename="renamed.csv", content_type="text/csv", data=b"PK\x03\x04not parsed"
    )

    with pytest.raises(UnsupportedFileError) as raised:
        ingestion_service.preview_import(
            cast(Session, None),
            uuid4(),
            upload,
            IngestionEntityType.PROJECT,
            limits=ingestion_service.ImportLimits(
                max_upload_bytes=1024,
                max_rows=100,
                max_columns=20,
                max_cell_chars=100,
            ),
        )

    assert raised.value.code == "UNSUPPORTED_FILE"
