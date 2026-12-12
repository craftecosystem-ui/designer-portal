import os
import uuid
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.core.db import db
from app.core.security import create_access_token, hash_password
from app.services import design_workshops as dw

_URL = os.environ.get("DATABASE_URL", "")
_LOCAL = any(host in _URL for host in ("localhost", "127.0.0.1"))

pytestmark = [pytest.mark.anyio]

STAGE_3 = "WORKSHOP_PLAN_PARTICIPANTS_OPENING"
STAGE_6 = "EXISTING_PRODUCTS_BASELINE"


@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="module")
async def world():
    if not _LOCAL:
        pytest.skip("needs a LOCAL database; refuses to run against a remote DATABASE_URL")
    tag = uuid.uuid4().hex[:8]
    await db.connect()
    try:
        user = await db.user.create(data={
            "email": f"ref-test-{tag}@example.org", "name": "Ref Test", "role": "ADMIN",
            "passwordHash": hash_password("unused"),
        })
        craft = await db.craft.create(data={
            "name": f"Ikat weaving {tag}", "localName": "Bandha", "createdById": user.id,
        })
        workshop = await db.workshop.create(data={
            "title": f"Cluster workshop {tag}", "date": "2026-02-01T00:00:00Z",
            "place": "Bargarh", "createdById": user.id,
        })
        location = await db.location.create(data={
            "latitude": 21.33, "longitude": 83.62, "village": "Barpali",
            "state": "Odisha", "district": "Bargarh",
        })

        latha = await db.artisan.create(data={
            "name": f"Latha Devi {tag}", "localName": "ଲତା", "gender": "Female",
            "phone": "9876500001", "place": "Barpali", "createdById": user.id,
            "craftId": craft.id, "locationId": location.id, "workshopId": workshop.id,
            "extraMetadata": _json({"experienceYears": 22}),
        })
        mohan = await db.artisan.create(data={
            "name": f"Mohan Meher {tag}", "place": "Sonepur", "createdById": user.id,
            "craftId": craft.id,
        })
        await db.workshopartisan.create(
            data={"workshopId": workshop.id, "artisanId": mohan.id}
        )
        outsider = await db.artisan.create(data={
            "name": f"Sita Bai {tag}", "place": "Kutch", "createdById": user.id,
        })

        await db.mediafile.create(data={
            "originalFilename": "latha.jpg", "mediaType": "IMAGE", "mimeType": "image/jpeg",
            "sizeBytes": 1024, "bucket": "test", "objectKey": f"artisans/{tag}/latha.jpg",
            "uploadedById": user.id, "artisanId": latha.id,
        })
        for index in range(12):
            await db.mediafile.create(data={
                "originalFilename": f"latha-{index}.jpg", "mediaType": "IMAGE",
                "mimeType": "image/jpeg", "sizeBytes": 1024, "bucket": "test",
                "objectKey": f"artisans/{tag}/latha-extra-{index}.jpg",
                "uploadedById": user.id, "artisanId": latha.id,
            })
        await db.mediafile.create(data={
            "originalFilename": "mohan.jpg", "mediaType": "IMAGE", "mimeType": "image/jpeg",
            "sizeBytes": 1024, "bucket": "test", "objectKey": f"artisans/{tag}/mohan.jpg",
            "uploadedById": user.id, "artisanId": mohan.id,
        })

        products: dict[str, object] = {}
        for owner, name, price in (
            (latha, "Sambalpuri saree", 4500),
            (latha, "Cotton stole", 900),
            (mohan, "Ikat yardage", 2200),
            (outsider, "Ajrakh dupatta", 1500),
        ):
            row = await db.productdocumentation.create(data={
                "craftName": craft.name, "place": owner.place, "artisanName": owner.name,
                "productName": f"{name} {tag}", "sellingPrice": price,
                "productType": "FINISHED_GOOD",
                "rawMaterialsUsed": "Cotton yarn", "productFunctionUse": "Daily wear",
                "createdById": user.id, "artisanId": owner.id,
                "workshopId": workshop.id if owner is not outsider else None,
            })
            products[name] = row

        products["Gift box"] = await db.productdocumentation.create(data={
            "craftName": craft.name, "place": "Kutch", "artisanName": outsider.name,
            "productName": f"Gift box {tag}", "productType": "PACKAGING",
            "createdById": user.id, "artisanId": outsider.id,
        })

        await db.mediafile.create(data={
            "originalFilename": "saree.jpg", "mediaType": "IMAGE", "mimeType": "image/jpeg",
            "sizeBytes": 2048, "bucket": "test", "objectKey": f"products/{tag}/saree.jpg",
            "uploadedById": user.id, "productId": products["Sambalpuri saree"].id,
        })

        tool = await db.tooldocumentation.create(data={
            "craftName": craft.name, "place": "Barpali", "artisanName": latha.name,
            "toolkitName": f"Pit loom {tag}", "localName": "Khadi", "material": "Teak",
            "processUsedIn": "Weaving", "replacementCost": 12000,
            "createdById": user.id, "artisanId": latha.id, "workshopId": workshop.id,
        })
        process = await db.process.create(data={
            "name": f"Tie and dye {tag}", "productId": products["Sambalpuri saree"].id,
            "notes": "Yarn is tied in sections, dyed dark, then untied and washed.",
            "preProcessAvailable": True,
            "createdById": user.id, "workshopId": workshop.id,
        })
        await db.processstep.create(data={
            "processId": process.id, "name": "Tying", "sortOrder": 0,
        })
    finally:
        await db.disconnect()

    return {
        "tag": tag, "user": user, "craft": craft, "workshop": workshop,
        "latha": latha, "mohan": mohan, "outsider": outsider,
        "products": products, "tool": tool, "process": process,
    }


def _json(data):
    from prisma import Json

    return Json(data)


@pytest.fixture(scope="module")
async def client(world):
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as c:
        c.headers.update(
            {"Authorization": f"Bearer {create_access_token(subject=world['user'].id)}"}
        )
        yield c


@pytest.fixture
def linked(client, world):
    response = client.post("/api/design-workshops", json={
        "title": f"Design workshop {uuid.uuid4().hex[:6]}", "workshopId": world["workshop"].id,
    })
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _refs(client, workshop_id, **params):
    response = client.get(
        f"/api/design-workshops/{workshop_id}/references", params=params
    )
    assert response.status_code == 200, response.text
    return response.json()


def _save(client, workshop_id, stage_key, entity_key, rows, **kw):
    response = client.put(
        f"/api/design-workshops/{workshop_id}/stages/{stage_key}",
        json={
            "entries": [
                {"entityKey": entity_key, "ordinal": i, "data": row}
                for i, row in enumerate(rows)
            ],
            **kw,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def _read(client, workshop_id, stage_key, entity_key):
    payload = client.get(
        f"/api/design-workshops/{workshop_id}/stages/{stage_key}"
    ).json()
    return payload["collections"].get(entity_key, [])


async def test_an_unknown_scope_is_refused(client, linked):
    response = client.get(
        f"/api/design-workshops/{linked}/references",
        params={"model": "Artisan", "scope": "CLUSTER"},
    )
    assert response.status_code == 422, response.text


async def test_an_unknown_model_is_refused(client, linked):
    response = client.get(
        f"/api/design-workshops/{linked}/references", params={"model": "Sasquatch"}
    )
    assert response.status_code == 422, response.text


async def test_a_hand_typed_participant_narrows_to_nothing_rather_than_to_everything(
    client, linked
):
    _save(client, linked, STAGE_3, "participant",
          [{"_clientKey": "walkin", "name": "Walked in on day two"}])
    entry_id = _read(client, linked, STAGE_3, "participant")[0]["_entryId"]

    payload = _refs(client, linked, model="ProductDocumentation", filterBy=entry_id)
    assert payload["options"] == []


async def test_the_designer_s_own_correction_is_not_reverted(client, linked, world):
    row_in = {"_clientKey": "p1", "artisanRef": world["latha"].id, "name": "Latha (Ammaji)"}
    _save(client, linked, STAGE_3, "participant", [row_in])
    _save(client, linked, STAGE_3, "participant", [row_in])

    row = _read(client, linked, STAGE_3, "participant")[0]
    assert row["name"] == "Latha (Ammaji)"
    assert row["village"] == "Barpali", "the blanks are still filled in"


async def test_re_pointing_at_a_thinly_documented_artisan_clears_what_it_cannot_answer(
    client, linked, world
):
    _save(client, linked, STAGE_3, "participant",
          [{"_clientKey": "p1", "artisanRef": world["latha"].id}])
    filled = _read(client, linked, STAGE_3, "participant")[0]
    assert filled["phone"] == "+91 9876500001", "the fixture has to start fully hydrated"
    assert filled["photo"]

    re_pointed = {k: v for k, v in filled.items() if not k.startswith("_")}
    re_pointed["_clientKey"] = "p1"
    re_pointed["artisanRef"] = world["outsider"].id
    _save(client, linked, STAGE_3, "participant", [re_pointed])

    row = _read(client, linked, STAGE_3, "participant")[0]
    assert row["artisanRef"] == world["outsider"].id
    assert row["name"] == world["outsider"].name
    assert row["village"] == "Kutch", "what the new artisan DOES say still overwrites"
    for stale in ("phone", "gender", "localName", "experienceYears", "specialisation", "photo"):
        assert not row.get(stale), f"{stale} still holds the previous artisan's answer"


async def test_the_copy_survives_the_record_it_was_copied_from(client, linked, world):
    _save(client, linked, STAGE_3, "participant",
          [{"_clientKey": "p1", "artisanRef": world["latha"].id}])
    saved = _read(client, linked, STAGE_3, "participant")[0]
    assert saved["name"] == world["latha"].name

    gone = {k: v for k, v in saved.items() if not k.startswith("_")}
    gone["_clientKey"] = "p1"
    gone["artisanRef"] = "cl00000000000000gone"
    gone["attendedDays"] = 4
    _save(client, linked, STAGE_3, "participant", [gone])

    row = _read(client, linked, STAGE_3, "participant")[0]
    assert row["name"] == world["latha"].name, "the copy is what the report prints"
    assert row["village"] == "Barpali"
    assert row["artisanRef"] == "cl00000000000000gone"
    assert row["attendedDays"] == 4, "the rest of the row still saves"


async def test_a_gallery_is_seeded_but_never_replaced(client, linked, world):
    saree = world["products"]["Sambalpuri saree"]
    mine = ["photo-taken-in-the-room"]
    _save(client, linked, STAGE_6, "existingProduct",
          [{"_clientKey": "e1", "productRef": saree.id, "productPhotos": mine}])
    assert _read(client, linked, STAGE_6, "existingProduct")[0]["productPhotos"] == mine

    _save(client, linked, STAGE_6, "existingProduct",
          [{"_clientKey": "e2", "productRef": saree.id}])
    seeded = next(r for r in _read(client, linked, STAGE_6, "existingProduct")
                  if r.get("_clientKey") == "e2")
    assert len(seeded["productPhotos"]) == 1


async def test_a_stage_one_save_without_a_title_does_not_500(client, linked, world):
    before = client.get(f"/api/design-workshops/{linked}").json()["title"]
    response = client.put(
        f"/api/design-workshops/{linked}/stages/WORKSHOP_SETUP",
        json={"entries": [{"entityKey": "workshopSetup",
                           "data": {"clusterName": "Barpali", "craftRef": world["craft"].id}}]},
    )
    assert response.status_code == 200, response.text
    after = client.get(f"/api/design-workshops/{linked}").json()
    assert after["title"] == before, "the workshop keeps the title it has"
    assert after["clusterName"] == "Barpali"


class _Row:
    def __init__(self, **fields):
        self.__dict__.update(fields)

    def __getattr__(self, _name):
        return None


def _matches(row, clause) -> bool:
    for key, value in clause.items():
        if key == "AND":
            if not all(_matches(row, c) for c in value):
                return False
        elif key == "OR":
            if not any(_matches(row, c) for c in value):
                return False
        elif key == "workshops":
            some = value["some"]
            links = getattr(row, "workshops", None) or []
            if not any(all(getattr(link, k, None) == v for k, v in some.items())
                       for link in links):
                return False
        elif isinstance(value, dict):
            if set(value) - {"contains", "mode"}:
                raise AssertionError(f"the fake delegate cannot evaluate {key}={value!r}")
            if str(value["contains"]).casefold() not in str(getattr(row, key, "") or "").casefold():
                return False
        elif getattr(row, key, None) != value:
            return False
    return True


class _Delegate:
    def __init__(self, rows):
        self._rows = rows

    async def find_many(self, where=None, order=None, take=None, include=None):
        hits = [r for r in self._rows if _matches(r, where or {})]
        return hits[:take] if take else hits

    async def find_unique(self, where=None):
        return next((r for r in self._rows if r.id == (where or {}).get("id")), None)


class _FakeDb:
    def __init__(self, rows_by_delegate):
        self._rows = rows_by_delegate

    def __getattr__(self, name):
        return _Delegate(self._rows.get(name, []))

    async def query_raw(self, _sql, _ids, *_binds):
        return []


_ASKING = SimpleNamespace(id="dw_1", workshopId="wsp_here")


def _product(**overrides):
    fields = {
        "id": "prd_here", "productName": "Sambalpuri saree", "workshopId": "wsp_here",
        "artisanId": "art_1", "craftName": "Ikat weaving", "artisanName": "Latha Devi",
        "createdById": "usr_1", "media": [], "location": None,
    }
    fields.update(overrides)
    return _Row(**fields)


async def _options(monkeypatch, *, rows, **kwargs):
    monkeypatch.setattr(dw, "db", _FakeDb({"productdocumentation": rows}))
    return await dw.reference_options(
        _ASKING, "ProductDocumentation", scope="WORKSHOP", viewer=SimpleNamespace(id="usr_2"),
        **kwargs,
    )


async def test_a_record_the_caller_may_not_read_answers_exactly_as_a_missing_one(monkeypatch):
    async def _only_mine(_viewer):
        return {"createdById": "usr_2"}

    monkeypatch.setattr(dw, "viewable_where", _only_mine)
    withheld = await _options(
        monkeypatch,
        rows=[_product(createdById="usr_1", workshopId="wsp_elsewhere")],
        record_id="prd_here",
    )
    absent = await _options(monkeypatch, rows=[], record_id="prd_here")
    assert withheld == absent, "a withheld record must be indistinguishable from a missing one"
    assert withheld["outOfScope"] is False
    assert withheld["options"] == []
    assert withheld["outOfScopeOption"] is None, "the out-of-band key must not leak it either"


def _entry(**overrides):
    fields = {"id": "ent_synced", "clientKey": "ck_made_offline", "designWorkshopId": "dw_1",
              "entityKey": "prototype", "ordinal": 0,
              "data": {"prototypeCode": "P-01", "name": "Shoulder bag"}}
    fields.update(overrides)
    return _Row(**fields)


async def _in_record(monkeypatch, *, rows, record_id=""):
    monkeypatch.setattr(dw, "db", _FakeDb({"dwstageentry": rows}))
    entity = dw._dw_entity("DwPrototype")
    assert entity is not None, "the registry no longer declares DwPrototype; this test is stale"
    return await dw._in_record_options(_ASKING, entity, None, 25, record_id=record_id)


async def test_the_second_identifier_does_not_widen_past_this_workshop(monkeypatch):
    other = _entry(id="ent_other", clientKey="ck_elsewhere", designWorkshopId="dw_2")
    payload = await _in_record(monkeypatch, rows=[other], record_id="ck_elsewhere")
    assert payload["options"] == []
    assert payload["outOfScope"] is False, (
        "an in-record ref reports no out-of-scope row: another workshop's entry is not a "
        "candidate this field is refusing, it is not a candidate at all"
    )


class _CapturingDelegate:
    def __init__(self, sink):
        self._sink = sink

    async def find_many(self, where=None, order=None, take=None, include=None):
        self._sink.append(where or {})
        return []

    async def find_unique(self, where=None):
        return None


class _CapturingDb:
    def __init__(self, sink):
        self._sink = sink

    def __getattr__(self, _name):
        return _CapturingDelegate(self._sink)

    async def query_raw(self, _sql, _ids, *_binds):
        return []


async def test_an_account_scoped_model_is_refused_rather_than_served_wide(monkeypatch):
    seen: list[dict] = []
    monkeypatch.setattr(dw, "db", _CapturingDb(seen))

    with pytest.raises(HTTPException) as refused:
        await dw.reference_options(_ASKING, "Questionnaire", scope="ALL")
    assert refused.value.status_code == 401
    assert seen == [], "the table was queried before the refusal"

    await dw.reference_options(_ASKING, "ToolDocumentation", scope="ALL")
    assert len(seen) == 1
