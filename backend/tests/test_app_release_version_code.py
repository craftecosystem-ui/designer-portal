from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.api.routes import app_release
from app.schemas.app_release import AppReleasePublishRequest


class _Releases:
    def __init__(self) -> None:
        self.created: list[dict[str, Any]] = []

    async def create(self, data: dict[str, Any]) -> dict[str, Any]:
        self.created.append(data)
        return data


@pytest.fixture()
def releases(monkeypatch: pytest.MonkeyPatch) -> _Releases:
    store = _Releases()
    monkeypatch.setattr(app_release, "db", SimpleNamespace(apprelease=store))
    monkeypatch.setattr(app_release, "public_url_for_key", lambda key: f"https://cdn.example/{key}")
    return store


@pytest.mark.parametrize(("name", "code"), [("0.0.1", 28), ("0.0.1", 23), ("0.0.2", 29)])
async def test_the_version_code_is_stored_as_sent(
    releases: _Releases, name: str, code: int
) -> None:
    body = AppReleasePublishRequest(
        versionCode=code,
        versionName=name,
        objectKey="apk/app.apk",
        sizeBytes=66_000_000,
        sha256="a" * 64,
    )
    await app_release.publish_release(body, current_user=SimpleNamespace(id="admin"))
    assert releases.created[-1]["versionCode"] == code
    assert releases.created[-1]["versionName"] == name


def test_a_release_without_a_size_is_refused() -> None:
    fields: dict[str, Any] = {
        "versionCode": 30,
        "versionName": "0.0.3",
        "objectKey": "apk/app.apk",
        "sha256": "b" * 64,
    }
    with pytest.raises(ValidationError) as refused:
        AppReleasePublishRequest(**fields)
    assert [error["loc"] for error in refused.value.errors()] == [("sizeBytes",)]


@pytest.mark.parametrize("sent", ["B" * 64, "b" * 63, "b" * 65, "g" * 64])
def test_a_digest_that_is_sent_must_be_64_lowercase_hex_characters(sent: str) -> None:
    with pytest.raises(ValidationError) as refused:
        AppReleasePublishRequest(
            versionCode=30,
            versionName="0.0.3",
            objectKey="apk/app.apk",
            sizeBytes=66_000_000,
            sha256=sent,
        )
    assert [error["loc"] for error in refused.value.errors()] == [("sha256",)]


@pytest.mark.parametrize("digest_fields", [{}, {"sha256": ""}])
async def test_a_release_without_a_digest_is_stored_with_the_one_computed_from_the_object(
    digest_fields: dict[str, Any], releases: _Releases, monkeypatch: pytest.MonkeyPatch
) -> None:
    read: list[str] = []

    def stream(object_key: str) -> tuple[str, int]:
        read.append(object_key)
        return "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad", 66_000_000

    monkeypatch.setattr(app_release, "stream_sha256", stream)
    body = AppReleasePublishRequest(
        versionCode=31,
        versionName="0.0.4",
        objectKey="apk/older.apk",
        sizeBytes=66_000_000,
        **digest_fields,
    )
    await app_release.publish_release(body, current_user=SimpleNamespace(id="admin"))
    assert read == ["apk/older.apk"]
    assert (
        releases.created[-1]["sha256"]
        == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    )
    assert releases.created[-1]["objectKey"] == "apk/older.apk"
    assert releases.created[-1]["url"] == "https://cdn.example/apk/older.apk"


async def test_a_digest_that_is_sent_is_stored_as_sent_without_reading_the_object(
    releases: _Releases, monkeypatch: pytest.MonkeyPatch
) -> None:
    def stream(object_key: str) -> tuple[str, int]:
        raise AssertionError("the object must not be read when the publisher sent its digest")

    monkeypatch.setattr(app_release, "stream_sha256", stream)
    body = AppReleasePublishRequest(
        versionCode=32,
        versionName="0.0.5",
        objectKey="apk/new.apk",
        sizeBytes=66_000_000,
        sha256="c" * 64,
    )
    await app_release.publish_release(body, current_user=SimpleNamespace(id="admin"))
    assert releases.created[-1]["sha256"] == "c" * 64


async def test_a_release_whose_object_cannot_be_read_is_refused_and_not_stored(
    releases: _Releases, monkeypatch: pytest.MonkeyPatch
) -> None:
    def stream(object_key: str) -> tuple[str, int]:
        raise OSError("NoSuchKey")

    monkeypatch.setattr(app_release, "stream_sha256", stream)
    body = AppReleasePublishRequest(
        versionCode=33, versionName="0.0.6", objectKey="apk/gone.apk", sizeBytes=66_000_000
    )
    with pytest.raises(HTTPException) as refused:
        await app_release.publish_release(body, current_user=SimpleNamespace(id="admin"))
    assert refused.value.status_code == 422
    assert "could not be read from storage" in str(refused.value.detail)
    assert releases.created == []
