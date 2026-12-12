import hashlib
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi import FastAPI

from app.api.routes import asr_models
from app.core import deps
from app.services import asr_artifacts
from app.services.asr_artifacts import ArtifactRefusal, AsrArtifact, AsrArtifactFile

MODEL_BYTES = bytes(range(256)) * 8 + b"\x99\x17\x03"
TOKENS_BYTES = b"".join(f"tok{i}\n".encode() for i in range(37))


def _sha(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


ARTIFACT_ID = "test-asr-artifact-2026-01-01"
MODEL_NAME = "model.int8.onnx"
TOKENS_NAME = "tokens.txt"


def _test_artifact() -> AsrArtifact:
    return AsrArtifact(
        artifact_id=ARTIFACT_ID,
        version="2026-01-01",
        quantisation="int8",
        languages=("hi-IN",),
        language_note="Synthetic row; measured on nothing and never published.",
        upstream_version="tests/test_asr_model_download.py",
        provenance="Written by this test module. These bytes are not a model.",
        files=(
            AsrArtifactFile(file_name=MODEL_NAME, sha256=_sha(MODEL_BYTES), bytes=len(MODEL_BYTES)),
            AsrArtifactFile(
                file_name=TOKENS_NAME, sha256=_sha(TOKENS_BYTES), bytes=len(TOKENS_BYTES)
            ),
        ),
    )


def _person(role: str = "DESIGNER") -> SimpleNamespace:
    return SimpleNamespace(id=f"user-{role.lower()}", email=f"{role}@example.test", role=role)


@pytest.fixture
def caller() -> dict[str, Any]:
    return {"user": _person("DESIGNER")}


@pytest.fixture
def client(caller: dict[str, Any]) -> httpx.AsyncClient:
    app = FastAPI()
    app.include_router(asr_models.router, prefix="/api")
    app.dependency_overrides[deps.get_current_user] = lambda: caller["user"]
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://asr.test"
    )


@pytest.fixture
def catalogue(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> AsrArtifact:
    artifact = _test_artifact()
    root = tmp_path / "asr-models"
    root.mkdir()
    monkeypatch.setattr(asr_artifacts, "store_root", lambda: root)
    monkeypatch.setattr(asr_artifacts, "ASR_MODEL_ARTIFACTS", (artifact,))
    asr_artifacts.clear_digest_cache()
    yield artifact
    asr_artifacts.clear_digest_cache()


@pytest.fixture
def published(catalogue: AsrArtifact) -> AsrArtifact:
    directory = asr_artifacts.artifact_dir(catalogue)
    assert directory is not None
    directory.mkdir(parents=True, exist_ok=True)
    (directory / MODEL_NAME).write_bytes(MODEL_BYTES)
    (directory / TOKENS_NAME).write_bytes(TOKENS_BYTES)
    return catalogue


def _artifact_of(payload: dict[str, Any]) -> dict[str, Any]:
    assert len(payload["artifacts"]) == 1
    return payload["artifacts"][0]


def _file_of(artifact: dict[str, Any], name: str) -> dict[str, Any]:
    return next(f for f in artifact["files"] if f["fileName"] == name)


def _model_url() -> str:
    return f"/api/asr-models/{ARTIFACT_ID}/files/{MODEL_NAME}"


async def test_the_published_digest_cannot_drift_from_the_bytes_it_describes(
    client: httpx.AsyncClient, published: AsrArtifact
):
    directory = asr_artifacts.artifact_dir(published)
    substituted = bytes(len(MODEL_BYTES))
    assert len(substituted) == len(MODEL_BYTES) and substituted != MODEL_BYTES
    (directory / MODEL_NAME).write_bytes(substituted)
    asr_artifacts.clear_digest_cache()

    async with client as c:
        manifest = await c.get("/api/asr-models")
        download = await c.get(_model_url())

    artifact = _artifact_of(manifest.json())
    entry = _file_of(artifact, MODEL_NAME)
    assert artifact["available"] is False
    assert artifact["unavailableReason"] == ArtifactRefusal.WRONG_DIGEST.value
    assert entry["sha256"] is None, "the manifest echoed a digest no file on this deployment has"
    assert published.files[0].sha256 not in manifest.text
    assert artifact["totalBytes"] is None

    assert download.status_code == 503
    assert substituted not in download.content


async def test_the_whole_file_arrives_and_hashes_to_the_published_digest(
    client: httpx.AsyncClient, published: AsrArtifact
):
    async with client as c:
        response = await c.get(_model_url())
    assert response.status_code == 200
    assert response.content == MODEL_BYTES
    assert hashlib.sha256(response.content).hexdigest() == published.files[0].sha256
    assert response.headers["content-length"] == str(len(MODEL_BYTES))
    assert response.headers["accept-ranges"] == "bytes"
    assert response.headers["content-type"] == "application/octet-stream"
    assert response.headers["etag"] == f'"{published.files[0].sha256}"'
    assert "no-transform" in response.headers["cache-control"]
    assert MODEL_NAME in response.headers["content-disposition"]


async def test_a_resume_from_the_middle_answers_206_at_exactly_that_offset(
    client: httpx.AsyncClient, published: AsrArtifact
):
    start = 1_000
    async with client as c:
        response = await c.get(_model_url(), headers={"Range": f"bytes={start}-"})
    size = len(MODEL_BYTES)
    assert response.status_code == 206
    assert response.headers["content-range"] == f"bytes {start}-{size - 1}/{size}"
    assert response.headers["content-length"] == str(size - start)
    assert response.content == MODEL_BYTES[start:]
    assert MODEL_BYTES[:start] + response.content == MODEL_BYTES


async def test_a_truncated_file_is_refused_rather_than_served_short(
    client: httpx.AsyncClient, published: AsrArtifact
):
    directory = asr_artifacts.artifact_dir(published)
    (directory / MODEL_NAME).write_bytes(MODEL_BYTES[:900])
    asr_artifacts.clear_digest_cache()

    async with client as c:
        manifest = await c.get("/api/asr-models")
        download = await c.get(_model_url())
        ranged = await c.get(_model_url(), headers={"Range": "bytes=0-99"})

    assert _artifact_of(manifest.json())["unavailableReason"] == ArtifactRefusal.WRONG_SIZE.value
    for response in (download, ranged):
        assert response.status_code == 503
        assert MODEL_BYTES[:100] not in response.content
    detail = download.json()["detail"]
    assert detail == "The offline speech model can't be downloaded right now. Try again later."


@pytest.mark.parametrize(
    "name", ["missing.onnx", "..%2F..%2Fetc%2Fpasswd", "model.int8.onnx.bak", "MODEL.INT8.ONNX"]
)
async def test_a_file_name_the_artifact_does_not_have_is_a_404_and_never_a_path(
    client: httpx.AsyncClient, published: AsrArtifact, name: str
):
    async with client as c:
        response = await c.get(f"/api/asr-models/{ARTIFACT_ID}/files/{name}")
    assert response.status_code == 404
    assert MODEL_BYTES not in response.content


_MAY_NOT_DOWNLOAD = sorted(set(deps.ROLE_RANK) - set(deps.DESIGN_WORKSHOP_ROLES))


@pytest.mark.parametrize("role", _MAY_NOT_DOWNLOAD)
async def test_an_account_that_cannot_run_a_workshop_is_refused_the_model(
    client: httpx.AsyncClient, published: AsrArtifact, caller: dict[str, Any], role: str
):
    caller["user"] = _person(role)
    async with client as c:
        manifest = await c.get("/api/asr-models")
        download = await c.get(_model_url())
        head = await c.head(_model_url())
    assert manifest.status_code == 403
    assert download.status_code == 403
    assert head.status_code == 403
    assert MODEL_BYTES not in download.content


async def test_an_unauthenticated_request_gets_401_and_no_bytes(published: AsrArtifact):
    app = FastAPI()
    app.include_router(asr_models.router, prefix="/api")
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://asr.test"
    ) as c:
        manifest = await c.get("/api/asr-models")
        download = await c.get(_model_url())
        ranged = await c.get(_model_url(), headers={"Range": "bytes=0-9"})
    assert manifest.status_code == 401
    assert download.status_code == 401
    assert ranged.status_code == 401
    assert MODEL_BYTES[:10] not in ranged.content


async def test_replacing_the_file_with_different_bytes_is_noticed_without_being_told(
    client: httpx.AsyncClient, published: AsrArtifact
):
    async with client as c:
        first = await c.get(_model_url())
        assert first.status_code == 200
        (asr_artifacts.artifact_dir(published) / MODEL_NAME).write_bytes(MODEL_BYTES + b"tail")
        second = await c.get(_model_url())
        manifest = await c.get("/api/asr-models")
    assert second.status_code == 503
    assert _artifact_of(manifest.json())["unavailableReason"] == ArtifactRefusal.WRONG_SIZE.value
