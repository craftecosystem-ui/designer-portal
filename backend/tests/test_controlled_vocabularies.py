import json
import os
import pathlib

import pytest

import app.services.stage_definitions  # noqa: F401
from app.services.report_builder import format_value
from app.services.stage_schema import (
    coerce_value,
    registry_version,
    stage_by_number,
    validate_entry,
)

ANDROID_ASSET = (
    pathlib.Path(__file__).resolve().parents[2]
    / "android" / "app" / "src" / "main" / "assets" / "design-workshop-schema.json"
)


@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


def _entity(stage_number: int, entity_key: str):
    entity = stage_by_number(stage_number).entity(entity_key)
    assert entity is not None, f"stage {stage_number} has no {entity_key!r} entity"
    return entity


@pytest.mark.parametrize(
    ("stage_number", "entity_key", "text_key", "enum_key", "recorded"),
    [
        (5, "tool", "toolType", "toolFamily", "Vessel over a firewood hearth"),
        (5, "tool", "toolType", "toolFamily", "Hand-turned warping frame"),
        (7, "surveyPlace", "placeType", "placeChannel",
         "State handloom emporium and adjoining retail row"),
    ],
)
def test_an_existing_free_text_answer_survives_the_new_enum_beside_it(
    stage_number, entity_key, text_key, enum_key, recorded
):
    entity = _entity(stage_number, entity_key)
    text_spec = entity.field(text_key)
    enum_spec = entity.field(enum_key)

    cleaned, errors = validate_entry(entity, {text_key: recorded}, enforce_required=False)
    assert errors.get(text_key) is None, f"a stored answer was rejected: {errors}"
    assert cleaned[text_key] == recorded
    assert format_value(text_spec, recorded) == recorded

    value, error = coerce_value(enum_spec, recorded)
    assert value is None and error, "the sentence would have been accepted as a token"


def test_the_bundled_android_asset_matches_the_registry_it_was_dumped_from():
    assert ANDROID_ASSET.exists(), f"the bundled registry is missing: {ANDROID_ASSET}"
    bundled = json.loads(ANDROID_ASSET.read_text(encoding="utf-8"))
    assert bundled["version"] == registry_version()


def _local_database_url() -> str:
    try:
        from app.core.config import get_settings

        return str(get_settings().database_url or "")
    except Exception:      # noqa: BLE001 - no settings at all is simply "not local"
        return os.environ.get("DATABASE_URL", "")


_LOCAL_DB = any(h in _local_database_url() for h in ("localhost", "127.0.0.1"))

needs_db = pytest.mark.skipif(
    not _LOCAL_DB, reason="needs a LOCAL database; refuses to run against a remote DATABASE_URL"
)

LEGACY_TOOL_TYPE = "Vessel over a firewood hearth"


@pytest.fixture(scope="module")
async def client():
    import uuid

    from fastapi.testclient import TestClient

    from app.core.db import db
    from app.core.security import create_access_token, hash_password
    from app.main import app

    await db.connect()
    try:
        user = await db.user.create(data={
            "email": f"vocab-test-{uuid.uuid4().hex[:8]}@example.org",
            "name": "Vocabulary Test",
            "role": "ADMIN",
            "passwordHash": hash_password("unused"),
        })
    finally:
        await db.disconnect()

    with TestClient(app) as c:
        c.headers.update({"Authorization": f"Bearer {create_access_token(subject=user.id)}"})
        yield c


@pytest.mark.anyio
@needs_db
async def test_a_tool_row_written_before_the_enum_existed_still_saves_and_still_prints(client):
    created = client.post("/api/design-workshops", json={"title": "Vocabulary round trip"})
    assert created.status_code == 201, created.text
    workshop_id = created.json()["id"]

    saved = client.put(
        f"/api/design-workshops/{workshop_id}/stages/TRADITIONAL_PROCESS_BASELINE",
        json={
            "entries": [{
                "entityKey": "tool",
                "ordinal": 0,
                "data": {
                    "_clientKey": "legacy-tool",
                    "name": "Dyeing vessel",
                    "toolType": LEGACY_TOOL_TYPE,
                },
            }],
            "submit": True,
        },
    )
    assert saved.status_code == 200, saved.text
    assert saved.json()["errors"] == {}, "a stage written last season was refused at submit"

    rows = client.get(
        f"/api/design-workshops/{workshop_id}/stages/TRADITIONAL_PROCESS_BASELINE"
    ).json()["collections"]["tool"]
    assert [r["toolType"] for r in rows] == [LEGACY_TOOL_TYPE], "the stored sentence changed"

    preview = client.get(f"/api/design-workshops/{workshop_id}/report/preview")
    assert preview.status_code == 200, preview.text
    assert LEGACY_TOOL_TYPE in json.dumps(preview.json(), ensure_ascii=False), \
        "the answer was accepted and stored, then dropped out of the report"


@pytest.mark.anyio
@needs_db
async def test_the_same_sentence_offered_to_the_enum_is_refused_without_taking_the_row_with_it(
    client
):
    created = client.post("/api/design-workshops", json={"title": "Vocabulary counterfactual"})
    workshop_id = created.json()["id"]

    saved = client.put(
        f"/api/design-workshops/{workshop_id}/stages/TRADITIONAL_PROCESS_BASELINE",
        json={
            "entries": [{
                "entityKey": "tool",
                "ordinal": 0,
                "data": {
                    "_clientKey": "counterfactual",
                    "name": "Dyeing vessel",
                    "toolType": LEGACY_TOOL_TYPE,
                    "toolFamily": LEGACY_TOOL_TYPE,
                },
            }],
        },
    )
    assert saved.status_code == 200, saved.text
    assert "toolFamily" in saved.json()["errors"].get("tool[0]", {})

    rows = client.get(
        f"/api/design-workshops/{workshop_id}/stages/TRADITIONAL_PROCESS_BASELINE"
    ).json()["collections"]["tool"]
    assert rows[0]["toolType"] == LEGACY_TOOL_TYPE
    assert not rows[0].get("toolFamily")
