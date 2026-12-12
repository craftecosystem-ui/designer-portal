from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.api.routes import media

GIB = 1024 * 1024 * 1024


def _settings(ceiling: int = GIB):
    return SimpleNamespace(media_upload_max_bytes=ceiling)


def _assert_ok(mime: str, size: int = 1024, ceiling: int = GIB) -> None:
    media._assert_uploadable(mime, size, _settings(ceiling))


def _refusal(mime: str, size: int = 1024, ceiling: int = GIB) -> HTTPException:
    with pytest.raises(HTTPException) as excinfo:
        media._assert_uploadable(mime, size, _settings(ceiling))
    return excinfo.value


@pytest.mark.parametrize(
    "mime",
    [
        "text/html",
        "TEXT/HTML",
        "text/html; charset=utf-8",
        "application/xhtml+xml",
        "text/javascript",
        "application/javascript",
        "application/hta",
    ],
)
def test_a_type_a_browser_executes_is_refused(mime):
    assert _refusal(mime).status_code == 422


def test_the_deny_list_beats_the_family_it_sits_inside():
    assert _refusal("text/html").status_code == 422
    _assert_ok("text/plain")
    _assert_ok("text/csv")


@pytest.mark.parametrize("mime", ["", "   ", "not-a-mime-type", "application/x-shockwave-flash"])
def test_anything_outside_the_families_is_refused(mime):
    assert _refusal(mime).status_code == 422


@pytest.mark.parametrize(
    ("mime", "source"),
    [
        ("image/jpeg", "every camera capture on both clients"),
        ("image/png", "MediaCaptureField imageAccept"),
        ("image/heic", "iOS photographs; MediaCaptureField imageAccept"),
    ],
)
def test_a_type_the_fleet_sends_is_accepted(mime, source):
    _assert_ok(mime)


def test_svg_is_refused_because_it_is_a_script_capable_xml_document():
    assert _refusal("image/svg+xml").status_code == 422


def test_a_declared_size_over_the_ceiling_is_413():
    refusal = _refusal("video/mp4", size=2 * GIB)
    assert refusal.status_code == 413
    assert "1024 MB" in refusal.detail


def _complete(mime: str, *, user_id: str = "u-the-uploader"):
    import asyncio

    from app.schemas.media import MediaCompleteRequest

    payload = MediaCompleteRequest(
        originalFilename="pit-loom.jpg",
        mediaType="IMAGE",
        mimeType=mime,
        sizeBytes=1024,
        objectKey=f"media/{user_id}/pit-loom-030920261412.jpg",
    )
    return asyncio.run(
        media.complete_media_upload(payload, current_user=SimpleNamespace(id=user_id))
    )


def test_complete_refuses_a_type_that_was_swapped_after_the_presign():
    with pytest.raises(HTTPException) as excinfo:
        _complete("text/html")

    assert excinfo.value.status_code == 422
    assert excinfo.value.detail == "text/html cannot be uploaded here."


@pytest.mark.parametrize("mime", ["application/xhtml+xml", "text/javascript", "TEXT/HTML"])
def test_complete_runs_the_same_deny_list_as_the_presign_door(mime):
    with pytest.raises(HTTPException) as excinfo:
        _complete(mime)
    assert excinfo.value.status_code == 422
