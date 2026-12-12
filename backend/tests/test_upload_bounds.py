import asyncio

import pytest
from fastapi import HTTPException

from app.services import uploads

MB = 1024 * 1024


class _CountingFile:
    def __init__(self, payload: bytes) -> None:
        self._payload = payload
        self._offset = 0
        self.reads: list[int] = []

    async def read(self, size: int = -1) -> bytes:
        self.reads.append(size)
        if size is None or size < 0:
            chunk = self._payload[self._offset :]
            self._offset = len(self._payload)
            return chunk
        chunk = self._payload[self._offset : self._offset + size]
        self._offset += len(chunk)
        return chunk

    @property
    def bytes_read(self) -> int:
        return self._offset


class _Request:
    def __init__(self, content_length: object = None) -> None:
        self.headers = {} if content_length is None else {"content-length": str(content_length)}


def _read(file, max_bytes: int, **kwargs):
    return asyncio.run(uploads.read_upload_bounded(file, max_bytes, **kwargs))


def test_a_content_length_over_the_limit_refuses_before_reading_a_byte():
    file = _CountingFile(b"z" * (12 * MB))
    with pytest.raises(HTTPException) as excinfo:
        _read(file, 8 * MB, request=_Request(800 * MB))
    assert excinfo.value.status_code == 413
    assert file.reads == []
    assert file.bytes_read == 0


def test_the_slack_is_not_a_loophole():
    file = _CountingFile(b"m" * (9 * MB))
    with pytest.raises(HTTPException):
        _read(file, 8 * MB, request=_Request(8 * MB + uploads.CONTENT_LENGTH_SLACK_BYTES + 1))
    assert file.reads == []


def test_a_lying_content_length_is_caught_by_the_loop():
    file = _CountingFile(b"w" * (40 * MB))
    with pytest.raises(HTTPException) as excinfo:
        _read(file, 8 * MB, request=_Request(1024))
    assert excinfo.value.status_code == 413


def test_the_loop_stops_within_one_chunk_of_the_limit():
    file = _CountingFile(b"w" * (40 * MB))
    with pytest.raises(HTTPException):
        _read(file, 8 * MB)
    assert file.bytes_read <= 8 * MB + uploads.CHUNK_BYTES


CARD_REMEDY = "Photograph the card alone rather than the whole page."
def _read_workbook(file, max_bytes: int, **kwargs):
    return asyncio.run(uploads.read_workbook_upload(file, max_bytes, **kwargs))


WRONG_TYPE = "That is not an Excel workbook. Download the annual plan pro-forma."
EMPTY = "The upload was empty. Attach the filled-in annual plan pro-forma."


class _NamedFile(_CountingFile):
    def __init__(self, payload: bytes, filename: str | None) -> None:
        super().__init__(payload)
        self.filename = filename


def test_the_workbook_door_refuses_a_wrong_extension_before_reading_a_byte():
    file = _NamedFile(b"x" * MB, "quarterly-report.docx")
    with pytest.raises(HTTPException) as excinfo:
        _read_workbook(file, 4 * MB, purpose="annual plan workbook",
                       wrong_type_detail=WRONG_TYPE, empty_detail=EMPTY)
    assert excinfo.value.status_code == 415
    assert file.reads == [], "the body must not be touched"
    assert file.bytes_read == 0


def test_the_workbook_door_still_bounds_the_body():
    with pytest.raises(HTTPException) as excinfo:
        _read_workbook(_NamedFile(b"x" * (6 * MB), "plan.xlsx"), 4 * MB,
                       purpose="annual plan workbook", wrong_type_detail=WRONG_TYPE,
                       empty_detail=EMPTY, remedy=CARD_REMEDY)
    assert excinfo.value.status_code == 413
    assert CARD_REMEDY in excinfo.value.detail
