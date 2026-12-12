from types import SimpleNamespace

import pytest

from app.core import config
from app.services import records, s3

UPLOADER = "user-the-researcher-who-recorded-it"
VIEWER = "user-the-researcher-reading-it"
STRANGER = "user-nobody-has-granted-anything-to"
OBJECT_KEY = "media/user-the-researcher-who-recorded-it/pit-loom-photo-1-030920261412.jpg"
STORED_URL = f"https://cdn.example.test/{OBJECT_KEY}"


def _encoded_media(**extra) -> dict:
    return {
        "id": "media-1",
        "originalFilename": "pit-loom.jpg",
        "mediaType": "IMAGE",
        "mimeType": "image/jpeg",
        "caption": "The pit loom, from the door",
        "uploadedById": UPLOADER,
        "objectKey": OBJECT_KEY,
        "url": STORED_URL,
        "sizeBytes": 2_402_113,
        **extra,
    }


def _viewer(user_id: str = VIEWER, role: str = "RESEARCHER"):
    return SimpleNamespace(id=user_id, role=role, canDownloadDataset=False)


class _Recorder:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def __call__(self, object_key, *, filename, mime_type, expires_in=900, disposition="attachment"):
        self.calls.append(
            {
                "object_key": object_key,
                "filename": filename,
                "mime_type": mime_type,
                "expires_in": expires_in,
                "disposition": disposition,
            }
        )
        return f"https://signed.example.test/{object_key}?X-Amz-Signature=deadbeef"


@pytest.fixture
def signer(monkeypatch) -> _Recorder:
    recorder = _Recorder()
    monkeypatch.setattr(s3, "presign_get_url", recorder)
    return recorder


@pytest.fixture
def flag(monkeypatch):
    def _set(enabled: bool, ttl: int = 900) -> None:
        monkeypatch.setattr(
            config,
            "get_settings",
            lambda: SimpleNamespace(
                media_presigned_reads=enabled, media_presigned_read_ttl_seconds=ttl
            ),
        )

    return _set


def test_with_the_flag_on_an_entitled_url_is_signed(flag, signer):
    flag(True, ttl=900)
    out = records.public_encode(_encoded_media(), _viewer(user_id=UPLOADER))

    assert out["url"].startswith("https://signed.example.test/")
    assert len(signer.calls) == 1
    assert signer.calls[0] == {
        "object_key": OBJECT_KEY,
        "filename": "pit-loom.jpg",
        "mime_type": "image/jpeg",
        "expires_in": 900,
        "disposition": "inline",
    }


def test_a_withheld_node_is_never_signed(flag, signer):
    flag(True)
    out = records.public_encode(_encoded_media(uploadedById=STRANGER), _viewer(user_id=VIEWER))

    for key in records._MEDIA_TAKEABLE_KEYS:
        assert key not in out, f"{key} must not survive for an unentitled caller"
    assert signer.calls == []


def test_an_html_typed_row_is_signed_as_an_inert_attachment(flag, signer):
    flag(True)
    records.public_encode(_encoded_media(mimeType="text/html"), _viewer(user_id=UPLOADER))

    assert len(signer.calls) == 1
    assert signer.calls[0]["mime_type"] == "application/octet-stream"
    assert signer.calls[0]["disposition"] == "attachment"


def test_an_svg_is_signed_as_an_inert_attachment(flag, signer):
    flag(True)
    records.public_encode(_encoded_media(mimeType="image/svg+xml"), _viewer(user_id=UPLOADER))

    assert signer.calls[0]["mime_type"] == "application/octet-stream"
    assert signer.calls[0]["disposition"] == "attachment", (
        "an SVG navigated to is an HTML document with script in it, whatever the picker calls it"
    )


def test_a_row_with_no_stored_type_signs_as_an_attachment(flag, signer):
    flag(True)
    records.public_encode(_encoded_media(mimeType=None), _viewer(user_id=UPLOADER))

    assert signer.calls[0] == {
        "object_key": OBJECT_KEY,
        "filename": "pit-loom.jpg",
        "mime_type": "application/octet-stream",
        "expires_in": 900,
        "disposition": "attachment",
    }


def test_the_source_row_is_untouched_by_signing(flag, signer):
    flag(True)
    row = SimpleNamespace(
        id="media-1",
        originalFilename="pit-loom.jpg",
        mimeType="image/jpeg",
        uploadedById=UPLOADER,
        objectKey=OBJECT_KEY,
        url=STORED_URL,
    )

    out = records.public_encode(row, _viewer(user_id=UPLOADER))

    assert out["url"].startswith("https://signed.example.test/")
    assert row.url == STORED_URL, "the stored column is the flip-back path; it must not be rewritten"
