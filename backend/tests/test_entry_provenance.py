from datetime import UTC, datetime
from types import SimpleNamespace

import app.services.stage_definitions  # noqa: F401
from app.services import design_workshops as dw, entry_provenance as ep
from app.services.stage_schema import all_entities

ASHA = SimpleNamespace(id="usr_asha", name="Asha Patel", role="DESIGNER")
RAVI = SimpleNamespace(id="usr_ravi", name="Ravi Kumar", role="DESIGNER")
MEENA = SimpleNamespace(id="usr_meena", name="Meena Iyer", role="RESEARCHER")

T0 = datetime(2026, 3, 1, 9, 0, tzinfo=UTC)
T1 = datetime(2026, 3, 8, 15, 30, tzinfo=UTC)


def _entity(key: str):
    entity = next((e for _stage, e in all_entities() if e.key == key), None)
    assert entity is not None, f"unknown entity {key}"
    return entity


class _Delegate:
    def __init__(self, rows):
        self._rows = rows

    async def find_many(self, where=None, include=None):
        wanted = set((where or {}).get("id", {}).get("in", []))
        return [r for r in self._rows if r.id in wanted]


class _FakeDb:
    def __init__(self, rows_by_delegate):
        self._rows = rows_by_delegate

    def __getattr__(self, name):
        return _Delegate(self._rows.get(name, []))

    async def query_raw(self, _sql, ids):
        return []


def _location_row(**overrides):
    fields = dict(
        state="Odisha", district="Bargarh", village="Barpali", pincode="768029",
        address="Weavers' lane, near the tank", placeName="Kharagpur",
        subjectLatitude=21.2, subjectLongitude=83.6,
        latitude=22.314, longitude=87.311, altitude=32.0, accuracy=26.0,
        capturedAt=datetime(2025, 3, 12, 9, 0),
    )
    fields.update(overrides)
    return SimpleNamespace(**fields)


def _artisan_row(**overrides):
    fields = dict(
        id="art_1", name="Latha Devi", localName="ଲତା ଦେବୀ", gender="Female",
        phone="9876500001", email="latha@example.org", place="Barpali",
        aadhaarNumber="234567890123", pehchanCardAvailable=True,
        pehchanCardNumber="PEHCHAN5678", address="House 4, Weavers' lane",
        notes="Prefers morning sessions.", dos="1. Speak in Odia\n2. Show samples",
        donts="1. Do not photograph the loom shed",
        extraMetadata={"experienceYears": 22, "age": 44},
        dateOfBirth=None, experienceYears=None, craftStartDate=None,
        recordedAt=datetime(2025, 3, 12, 9, 0), recordedTimezone="Asia/Kolkata",
        craft=SimpleNamespace(name="Sambalpuri Ikat"), location=_location_row(),
        createdById=MEENA.id,
    )
    fields.update(overrides)
    return SimpleNamespace(**fields)


async def _hydrate(monkeypatch, entity_key, sent, *, rows, previous=None, previous_provenance=None):
    monkeypatch.setattr(dw, "db", _FakeDb(rows))
    entry = dw.PendingEntry(
        entity=_entity(entity_key),
        data=dict(sent),
        previous=dict(previous or {}),
        row_id=None,
        ordinal=0,
        client_key="k1",
        previous_provenance=dict(previous_provenance or {}),
    )
    await dw.hydrate_entries([entry])
    return entry


def _merge(entry, user, now=T0):
    return ep.merge_entry_provenance(
        previous=entry.previous_provenance,
        previous_data=entry.previous,
        new_data=entry.data,
        hydrated=entry.hydrated,
        user=user,
        now=now,
    )


async def test_a_hydrated_field_is_attributed_to_the_records_author_not_the_designer(monkeypatch):
    entry = await _hydrate(
        monkeypatch, "participant", {"artisanRef": "art_1"}, rows={"artisan": [_artisan_row()]}
    )
    stamps = _merge(entry, ASHA)

    assert entry.data["name"] == "Latha Devi", "hydration itself must still work"
    name = stamps["name"]
    assert name["source"] == ep.SOURCE_REFERENCE
    assert name["by"] == MEENA.id, "the artisan's recorder, not the designer who picked her"
    assert (name["refModel"], name["refId"], name["refKey"]) == ("Artisan", "art_1", "name")

    misattributed = sorted(
        key for key, stamp in stamps.items()
        if key in entry.hydrated and stamp["by"] != MEENA.id
    )
    assert misattributed == []


async def test_the_field_the_designer_typed_is_theirs_even_on_the_same_row(monkeypatch):
    entry = await _hydrate(
        monkeypatch,
        "participant",
        {"artisanRef": "art_1", "phone": "9000011111"},
        rows={"artisan": [_artisan_row()]},
    )
    stamps = _merge(entry, ASHA)

    assert entry.data["phone"] == "9000011111", "the designer's own answer must not be overwritten"
    assert stamps["phone"] == {
        "by": ASHA.id, "byName": ASHA.name, "at": T0.isoformat(), "source": ep.SOURCE_DESIGNER
    }
    assert stamps["village"]["by"] == MEENA.id, "the untouched neighbour is still the record's"


async def test_editing_a_hydrated_field_moves_its_provenance_to_the_editor(monkeypatch):
    first = await _hydrate(
        monkeypatch, "participant", {"artisanRef": "art_1"}, rows={"artisan": [_artisan_row()]}
    )
    stored_data, stored_prov = dict(first.data), _merge(first, ASHA)
    assert stored_prov["village"]["by"] == MEENA.id

    second = await _hydrate(
        monkeypatch,
        "participant",
        {**stored_data, "village": "Bargarh Town"},
        rows={"artisan": [_artisan_row()]},
        previous=stored_data,
        previous_provenance=stored_prov,
    )
    after = _merge(second, RAVI, now=T1)

    assert after["village"] == {
        "by": RAVI.id, "byName": RAVI.name, "at": T1.isoformat(), "source": ep.SOURCE_DESIGNER
    }
    assert after["name"]["by"] == MEENA.id, "an untouched field keeps its original author"
    assert after["name"]["at"] == T0.isoformat(), "and its original timestamp — it did not change"


async def test_an_unchanged_field_is_not_re_attributed_to_whoever_saves_next(monkeypatch):
    first = await _hydrate(
        monkeypatch,
        "participant",
        {"artisanRef": "art_1", "phone": "9000011111"},
        rows={"artisan": [_artisan_row()]},
    )
    stored_data, stored_prov = dict(first.data), _merge(first, ASHA)

    resaved = await _hydrate(
        monkeypatch,
        "participant",
        dict(stored_data),
        rows={"artisan": [_artisan_row()]},
        previous=stored_data,
        previous_provenance=stored_prov,
    )
    after = _merge(resaved, RAVI, now=T1)

    assert after == stored_prov, "an unchanged re-save must change nothing at all"
    assert after["phone"]["by"] == ASHA.id


async def test_a_handset_that_has_never_read_the_stage_cannot_erase_its_provenance(monkeypatch):
    first = await _hydrate(
        monkeypatch, "participant", {"artisanRef": "art_1"}, rows={"artisan": [_artisan_row()]}
    )
    stored_data, stored_prov = dict(first.data), _merge(first, ASHA)

    phone_sent = {"phone": "9000022222"}
    merged = await _hydrate(
        monkeypatch,
        "participant",
        {**stored_data, **phone_sent},
        rows={"artisan": [_artisan_row()]},
        previous=stored_data,
        previous_provenance=stored_prov,
    )
    after = _merge(merged, RAVI, now=T1)

    assert after["phone"]["by"] == RAVI.id, "the one field the phone actually sent is his"
    reassigned = sorted(
        key for key in stored_prov
        if key != "phone" and after[key]["by"] != stored_prov[key]["by"]
    )
    assert reassigned == [], "a merge save reassigned fields the phone never saw"


async def test_one_designers_correction_does_not_reach_another_designers_workshop(monkeypatch):
    record = _artisan_row()
    before = dict(record.__dict__)

    asha_first = await _hydrate(
        monkeypatch, "participant", {"artisanRef": "art_1"}, rows={"artisan": [record]}
    )
    asha_data, asha_prov = dict(asha_first.data), _merge(asha_first, ASHA)
    asha_second = await _hydrate(
        monkeypatch,
        "participant",
        {**asha_data, "village": "Bargarh Town"},
        rows={"artisan": [record]},
        previous=asha_data,
        previous_provenance=asha_prov,
    )
    _merge(asha_second, ASHA, now=T1)

    ravi = await _hydrate(
        monkeypatch, "participant", {"artisanRef": "art_1"}, rows={"artisan": [record]}
    )
    ravi_prov = _merge(ravi, RAVI, now=T1)

    assert asha_second.data["village"] == "Bargarh Town"
    assert ravi.data["village"] == "Barpali", "Asha's edit must not reach Ravi's workshop"
    assert ravi_prov["village"]["by"] == MEENA.id, "nor may it move the record's authorship"
    assert record.__dict__ == before, "the canonical row must not be touched by an overlay write"
