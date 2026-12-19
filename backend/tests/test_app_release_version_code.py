from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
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
async def test_the_version_code_is_stored_as_sent(releases: _Releases, name: str, code: int) -> None:
    body = AppReleasePublishRequest(
        versionCode=code, versionName=name, objectKey="apk/app.apk", sizeBytes=66_000_000, sha256="a" * 64
    )
    await app_release.publish_release(body, current_user=SimpleNamespace(id="admin"))
    assert releases.created[-1]["versionCode"] == code
    assert releases.created[-1]["versionName"] == name


@pytest.mark.parametrize("missing", ["sizeBytes", "sha256"])
def test_a_release_without_a_size_or_a_digest_is_refused(missing: str) -> None:
    fields: dict[str, Any] = {
        "versionCode": 30,
        "versionName": "0.0.3",
        "objectKey": "apk/app.apk",
        "sizeBytes": 66_000_000,
        "sha256": "b" * 64,
    }
    del fields[missing]
    with pytest.raises(ValidationError) as refused:
        AppReleasePublishRequest(**fields)
    assert [error["loc"] for error in refused.value.errors()] == [(missing,)]
