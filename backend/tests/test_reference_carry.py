import re
from datetime import datetime
from types import SimpleNamespace

import pytest

import app.services.stage_definitions  # noqa: F401
from app.services import design_workshops as dw
from app.services.records import mask_identity_number
from app.services.stage_schema import (
    REFERENCE_HYDRATION,
    all_entities,
    coerce_value,
    field_to_dict,
)

def test_both_identity_numbers_arrive_masked_and_neither_arrives_bare():
    row = _artisan_row()
    data = dw.REFERENCE_MODELS["Artisan"].data(row, None)

    assert data["pehchanCardNumber"] == "XXXX XXXX 5678"
    assert data["aadhaarNumber"] == "XXXX XXXX 0123"
    assert row.pehchanCardNumber not in str(data), "the bare card number is in the carried data"
    assert row.aadhaarFingerprint not in str(data), "the Aadhaar fingerprint is in the carried data"


_SHAPE_WORDS = frozenset({"number", "no", "id", "the", "a", "of", "s"})


def test_the_carried_aadhaar_is_a_mask_a_key_value_and_never_a_column():
    aadhaar = _field("participant", "aadhaarNumber")
    pehchan = _field("participant", "artisanCardNo")

    assert aadhaar.report_role.value == "KEY_VALUE", (
        "participant.aadhaarNumber must print in the per-row key-value block, never as a seventh "
        "column of a participant table that is already inside submitted documents"
    )
    assert aadhaar.column_width_pct in (None, 0, 0.0), (
        "a KEY_VALUE field declaring a column width reads as a column waiting to be promoted"
    )

    widths = [f.column_width_pct for f in _entity("participant").fields
              if f.report_role.value == "TABLE_COLUMN" and not f.deprecated]
    assert abs(sum(widths) - 100.0) < 1e-6, (
        f"participant's declared table widths now sum to {sum(widths)}; at anything but exactly "
        "100 the proportional fallback is already governing and the no-seventh-column rule "
        "protects nothing"
    )

    once = mask_identity_number("234567890123")
    assert once == "XXXX XXXX 0123"
    assert mask_identity_number(once) == once, (
        "the mask is no longer idempotent, so records._IDENTITY_KEYS re-masking a stage entry by "
        "key name would corrupt the value instead of leaving it alone"
    )

    def naming_words(label: str) -> set[str]:
        return {
            w for w in re.split(r"[^a-z]+", label.lower())
            if w and w not in _SHAPE_WORDS
        }

    shared = naming_words(aadhaar.label) & naming_words(pehchan.label)
    assert shared == set(), (
        f"“{aadhaar.label}” and “{pehchan.label}” now share {sorted(shared)}, which is a word that "
        "names WHICH card rather than the shape of the box. Two masked rows reading "
        "“XXXX XXXX ####” must be told apart by their labels alone"
    )
    assert "aadhaar" in aadhaar.label.lower()
    assert naming_words(pehchan.label), f"“{pehchan.label}” no longer names a card at all"


def _valid_aadhaar() -> str:
    from app.services.artisan_identity import verhoeff_ok

    for last in "0123456789":
        candidate = f"23456789012{last}"
        if verhoeff_ok(candidate):
            return candidate
    raise AssertionError("no Verhoeff-valid Aadhaar in the candidate range")


def test_a_full_aadhaar_typed_into_the_carried_box_is_stored_as_the_mask():
    aadhaar = _field("participant", "aadhaarNumber")
    pehchan = _field("participant", "artisanCardNo")

    assert aadhaar.store_masked is True, (
        "participant.aadhaarNumber no longer declares store_masked, so a full number typed or read "
        "into it is stored verbatim on a permanent, grantee-readable stage entry — which is the "
        "state the owner's 2026-08-24 decision was made against"
    )

    real = _valid_aadhaar()
    grouped = f"{real[:4]} {real[4:8]} {real[8:]}"
    hyphenated = f"{real[:4]}-{real[4:8]}-{real[8:]}"
    mask = f"XXXX XXXX {real[-4:]}"
    for typed in (real, grouped, hyphenated, mask):
        stored, error = coerce_value(aadhaar, typed)
        assert error is None, f"{typed!r} was refused: {error}"
        assert stored == mask, f"{typed!r} was stored as {stored!r}"

    assert coerce_value(aadhaar, real)[1] is None

    stored, error = coerce_value(aadhaar, "hello world 1234")
    assert stored is None and error is not None, (
        f"a typed string that is not an Aadhaar number was stored as {stored!r}; the format check "
        "has to run BEFORE store_masked, or masking manufactures the defect it prevents"
    )
    assert aadhaar.text_format.value == "AADHAAR", (
        "the mask is only as good as the format beside it: store_masked alone is mask(anything), "
        "which is how a typo became a government identity number in a ministry document"
    )

    assert coerce_value(aadhaar, "x" * 21)[1] is not None

    assert pehchan.store_masked is False
    assert coerce_value(pehchan, "DL/2024/0001234")[0] == "DL/2024/0001234"

    assert field_to_dict(aadhaar, "participant")["storeMasked"] is True
    assert "storeMasked" not in field_to_dict(pehchan, "participant")


def test_the_device_fix_never_reaches_the_workshop_and_the_subject_pin_does():
    data = dw.REFERENCE_MODELS["Artisan"].data(_artisan_row(), None)
    assert data["subjectLocation"] == {"lat": 21.2, "lon": 83.6}
    assert "accuracy" not in data["subjectLocation"], "a hand-dropped pin has no error bar"

    no_pin = _artisan_row(location=_location_row(subjectLatitude=None, subjectLongitude=None))
    assert dw.REFERENCE_MODELS["Artisan"].data(no_pin, None)["subjectLocation"] is None


async def test_the_gps_address_never_becomes_the_artisans_stated_address(monkeypatch):
    no_stated_address = _artisan_row(
        address=None,
        location=_location_row(address="Plot 14, campus road, Kharagpur"),
    )
    data = await _hydrate(
        monkeypatch, "participant", {"artisanRef": "art_1"},
        rows={"artisan": [no_stated_address]},
    )
    assert "address" not in data, (
        f"the desk's address reached the participant roster as {data.get('address')!r}"
    )
    assert "Kharagpur" not in str(data), (
        "nothing derived from the device fix may cross — placeName is refused for the same reason"
    )
    assert data["village"] == "Barpali"
    assert data["district"] == "Bargarh"
    assert data["state"] == "Odisha"

    stated = await _hydrate(
        monkeypatch, "participant", {"artisanRef": "art_1"}, rows={"artisan": [_artisan_row()]},
    )
    assert stated["address"] == "House 4, Weavers' lane"


def _field(entity_key: str, field_key: str):
    entity = next(e for _s, e in all_entities() if e.key == entity_key)
    spec = entity.field(field_key)
    assert spec is not None, f"{entity_key}.{field_key} is not in the registry"
    return spec


def _entity(entity_key: str):
    return next(e for _s, e in all_entities() if e.key == entity_key)


def _location_row(**overrides):
    fields = dict(
        state="Odisha", district="Bargarh", village="Barpali", pincode="768029",
        address="Plot 14, campus road, Kharagpur", placeName="Kharagpur",
        subjectLatitude=21.2, subjectLongitude=83.6,
        latitude=22.314, longitude=87.311, altitude=32.0, accuracy=26.0,
        capturedAt=datetime(2025, 3, 12, 9, 0),
    )
    fields.update(overrides)
    return SimpleNamespace(**fields)


def _media_row(**overrides):
    fields = dict(id="med_x", mediaType="IMAGE", originalFilename="loom.jpg", extraMetadata=None)
    fields.update(overrides)
    return SimpleNamespace(**fields)


def _artisan_row(**overrides):
    fields = dict(
        id="art_1", name="Latha Devi", localName="ଲତା ଦେବୀ", gender="Female",
        phone="9876500001", email="latha@example.org", place="Barpali",
        aadhaarFingerprint="ab" * 32, aadhaarLast4="0123", pehchanCardAvailable=True,
        pehchanCardNumber="PEHCHAN5678", address="House 4, Weavers' lane",
        notes="Prefers morning sessions.", dos="1. Speak in Odia\n2. Show samples",
        donts="1. Do not photograph the loom shed",
        extraMetadata={"experienceYears": 22, "age": 44},
        dateOfBirth=None, experienceYears=None, craftStartDate=None,
        recordedAt=datetime(2025, 3, 12, 9, 0), recordedTimezone="Asia/Kolkata",
        craft=SimpleNamespace(name="Sambalpuri Ikat"), location=_location_row(),
        workshop=SimpleNamespace(title="Sambalpuri Ikat cluster survey, Barpali"),
        media=[
            _media_row(id="med_a1"),
            _media_row(id="med_a2", mediaType="AUDIO", originalFilename="introduction.m4a"),
        ],
    )
    fields.update(overrides)
    return SimpleNamespace(**fields)


def _process_row(**overrides):
    fields = dict(
        id="prc_1", name="Tie and dye", notes="Yarn is tied in sections, dyed, untied, washed.",
        preProcessAvailable=True, recordedAt=datetime(2025, 4, 4, 7, 0),
        product=SimpleNamespace(productName="Sambalpuri saree"),
        media=[_media_row(id="med_pr1", mediaType="VIDEO", originalFilename="pre-process.mp4")],
        steps=[
            SimpleNamespace(name="Washing", stepType="SEQUENTIAL", sortOrder=2, notes=None,
                            media=[]),
            SimpleNamespace(name="Tying", stepType="SEQUENTIAL", sortOrder=0,
                            notes="Cotton thread, section by section",
                            media=[_media_row(id="med_ps1")]),
            SimpleNamespace(name="Dyeing", stepType="GROUP", sortOrder=1, notes=None, media=[]),
        ],
    )
    fields.update(overrides)
    return SimpleNamespace(**fields)


def _response_row(**overrides):
    fields = dict(
        answerText="Twelve, and two of them belong to my brother.",
        notes="She hesitated before answering.",
        updatedAt=datetime(2026, 3, 14, 11, 30),
        question=SimpleNamespace(sectionCode="LOOMS", sectionTitle="Looms and equipment",
                                 prompt="How many looms do you own?"),
    )
    fields.update(overrides)
    return SimpleNamespace(**fields)


def _interview_row(**overrides):
    fields = dict(
        id="qi_1",
        title="Barpali weavers, group 2",
        interviewDate=datetime(2026, 3, 14, 9, 0),
        place="Barpali",
        language="Odia",
        notes="The second weaver's daughter translated for her.",
        status="APPROVED",
        artisanSetKey="wsh_1||art_1,art_2,art_3,art_4,art_5,art_6",
        recordedAt=datetime(2026, 3, 16, 8, 0),
        createdById="usr_9",
        workshop=SimpleNamespace(title="Sambalpuri Ikat cluster survey, Barpali"),
        artisans=[SimpleNamespace(artisanId=f"art_{n}",
                                 artisan=SimpleNamespace(name=f"Artisan {n}"))
                  for n in range(1, 7)],
        responses=[
            _response_row(),
            _response_row(question=SimpleNamespace(sectionCode="DYES",
                                                   sectionTitle="Dyes",
                                                   prompt="Which dyes?"),
                          answerText="Natural indigo.",
                          updatedAt=datetime(2026, 3, 14, 12, 0)),
            _response_row(question=SimpleNamespace(sectionCode="INCOME",
                                                  sectionTitle="Income",
                                                  prompt="Monthly income?"),
                          answerText="   ",
                          updatedAt=datetime(2026, 3, 14, 12, 15)),
            _response_row(question=SimpleNamespace(sectionCode="DYES",
                                                  sectionTitle="Dyes",
                                                  prompt="Where from?"),
                          answerText="Bought in Bargarh.",
                          updatedAt=datetime(2026, 3, 15, 7, 45)),
        ],
        media=[
            _media_row(id="med_q1", mediaType="AUDIO", originalFilename="sitting.m4a"),
            _media_row(id="med_q2", mediaType="IMAGE", originalFilename="group.jpg"),
        ],
    )
    fields.update(overrides)
    return SimpleNamespace(**fields)


class _Delegate:
    def __init__(self, rows):
        self._rows = rows

    async def find_many(self, where=None, include=None):
        wanted = set((where or {}).get("id", {}).get("in", []))
        return [r for r in self._rows if r.id in wanted]


class _FakeDb:
    def __init__(self, rows_by_delegate, photos):
        self._rows = rows_by_delegate
        self._photos = photos

    def __getattr__(self, name):
        return _Delegate(self._rows.get(name, []))

    async def query_raw(self, _sql, ids, *_binds):
        return [
            {"parent": parent, "id": media_id, "caption": caption}
            for parent, (media_id, caption) in self._photos.items()
            if parent in ids
        ]


async def _hydrate_entry(monkeypatch, entity_key, sent, *, rows, photos=None, previous=None):
    monkeypatch.setattr(dw, "db", _FakeDb(rows, photos or {}))
    entry = dw.PendingEntry(
        entity=_entity(entity_key), data=dict(sent), previous=dict(previous or {}),
        row_id=None, ordinal=0, client_key="k1",
    )
    await dw.hydrate_entries([entry])
    return entry


async def _hydrate(monkeypatch, entity_key, sent, *, rows, photos=None, previous=None):
    entry = await _hydrate_entry(
        monkeypatch, entity_key, sent, rows=rows, photos=photos, previous=previous
    )
    return entry.data


def _targets(path: str) -> set[str]:
    return set(REFERENCE_HYDRATION[path].values())


async def test_no_artisan_answer_or_name_crosses_from_an_interview(monkeypatch):
    row = _interview_row()
    data = await _hydrate(
        monkeypatch, "artisanBaseline", {"interviewRef": "qi_1"},
        rows={"questionnaireinterview": [row]},
    )
    stored = " || ".join(f"{k}={v!r}" for k, v in sorted(data.items()))
    forbidden = {
        "the answer text": "Twelve, and two of them belong to my brother",
        "a second answer": "Natural indigo",
        "the response note": "She hesitated",
        "the question prompt": "How many looms",
        "the section title": "Looms and equipment",
        "an artisan name": "Artisan 3",
        "the group re-identification key": "art_1,art_2",
        "the interview's own free prose": "second weaver's daughter",
        "the reviewer's verdict": "APPROVED",
        "a media id": "med_q1",
    }
    leaked = sorted(what for what, needle in forbidden.items() if needle in stored)
    assert leaked == [], (
        f"a questionnaire interview carried {leaked} onto a stage entry. Every one of these is "
        f"permanent, unredactable and readable by a grantee. Stored row: {stored}"
    )
    assert data["interviewQuestionsAnswered"] == 3
    assert data["interviewArtisanCount"] == 6


async def test_the_overview_narrative_the_designer_writes_is_never_overwritten(monkeypatch):
    assert "processOverview" not in _targets("traditionalProcess.processRef")
    data = await _hydrate(
        monkeypatch, "traditionalProcess", {"processRef": "prc_1"},
        rows={"process": [_process_row()]},
    )
    assert "processOverview" not in data


async def test_the_designers_own_answers_survive_the_widening(monkeypatch):
    typed = {
        "artisanRef": "art_1", "name": "Latha (Ammaji)", "email": "ammaji@example.org",
        "district": "Bolangir", "dos": "1. Ask before recording",
        "aadhaarNumber": "2345 6789 0123",
    }
    data = await _hydrate(
        monkeypatch, "participant", typed, rows={"artisan": [_artisan_row()]},
        previous={"artisanRef": "art_1"},
    )
    for key, value in typed.items():
        assert data[key] == value, f"{key} was reverted to the record's answer"
    assert data["state"] == "Odisha", "the blanks are still filled in"


def test_the_photograph_lookup_carries_nothing_a_media_entitlement_would_gate():
    assert {f.name for f in dw.ReferencePhoto.__dataclass_fields__.values()} == {"id", "caption"}


class _StageRows:
    def __init__(self, rows):
        self._rows = rows

    async def find_many(self, where=None, include=None, order=None, take=None):
        where = where or {}
        keys = set((where.get("entityKey") or {}).get("in", []))
        out = []
        for row in self._rows:
            if row.designWorkshopId != where.get("designWorkshopId"):
                continue
            if keys and row.entityKey not in keys:
                continue
            if "deletedAt" in where and row.deletedAt is not where["deletedAt"]:
                continue
            out.append(row)
        return out


class _WorkshopDb:
    def __init__(self, rows):
        self.dwstageentry = _StageRows(rows)


def _stage_row(entity_key, row_id, data, **overrides):
    fields = dict(
        id=row_id,
        designWorkshopId="dw_1",
        entityKey=entity_key,
        data=dict(data),
        clientKey=None,
        deletedAt=None,
        createdById="usr_maker",
    )
    fields.update(overrides)
    return SimpleNamespace(**fields)


_PROTOTYPE_DATA = {
    "prototypeCode": "PT-01",
    "name": "Bandha tote, wide gusset",
    "materials": ["Cotton", "Jute webbing"],
    "lengthCm": 38.0,
    "widthCm": 12.0,
    "heightCm": 34.0,
    "weightG": 420.0,
    "dimensionsNote": "38 x 12 x 34, handle drop 24",
    "makingTimeDays": 3.5,
    "processSummary": "Warped on the pit loom, tied in four bands.",
    "materialCost": "1200.00",
    "labourCost": "800.00",
    "prototypePhotos": ["med_a", "med_b"],
}


async def _hydrate_internal(monkeypatch, entity_key, sent, *, rows, previous=None, workshop="dw_1"):
    monkeypatch.setattr(dw, "db", _WorkshopDb(rows))
    entry = dw.PendingEntry(
        entity=_entity(entity_key), data=dict(sent), previous=dict(previous or {}),
        row_id=None, ordinal=0, client_key="k1",
    )
    await dw.hydrate_entries([entry], workshop_id=workshop)
    return entry


async def test_the_boxes_the_designer_answered_are_left_exactly_as_they_answered_them(monkeypatch):
    entry = await _hydrate_internal(
        monkeypatch,
        "finalProduct",
        {
            "prototypeRef": "ent_proto",
            "name": "Bandha tote (retail)",
            "lengthCm": 39.5,
            "materials": ["Cotton"],
        },
        rows=[_stage_row("prototype", "ent_proto", _PROTOTYPE_DATA)],
    )

    assert entry.data["name"] == "Bandha tote (retail)"
    assert entry.data["lengthCm"] == 39.5
    assert entry.data["materials"] == ["Cotton"]
    assert entry.data["widthCm"] == 12.0
    assert entry.data["weightG"] == 420.0


async def test_a_prototype_from_another_workshop_reaches_nothing(monkeypatch):
    entry = await _hydrate_internal(
        monkeypatch,
        "finalProduct",
        {"prototypeRef": "ent_proto"},
        rows=[_stage_row("prototype", "ent_proto", _PROTOTYPE_DATA, designWorkshopId="dw_2")],
    )
    assert entry.data == {"prototypeRef": "ent_proto"}
    assert entry.hydrated == {}


async def test_a_deleted_prototype_hydrates_nothing_and_disturbs_nothing(monkeypatch):
    entry = await _hydrate_internal(
        monkeypatch,
        "finalProduct",
        {"prototypeRef": "ent_proto", "name": "Bandha tote (retail)"},
        rows=[
            _stage_row(
                "prototype", "ent_proto", _PROTOTYPE_DATA, deletedAt=datetime(2026, 8, 1, 9, 0)
            )
        ],
    )
    assert entry.data == {"prototypeRef": "ent_proto", "name": "Bandha tote (retail)"}


class _CraftListDb:
    def __init__(self, crafts):
        rows = {c.id: c for c in crafts}

        class _Crafts:
            async def find_many(self, where):
                return [rows[i] for i in where["id"]["in"] if i in rows]

        self.craft = _Crafts()


def _setup_entry(sent, previous=None):
    return dw.PendingEntry(
        entity=_entity("workshopSetup"), data=dict(sent), previous=dict(previous or {}),
        row_id=None, ordinal=0, client_key="k1",
    )


_UNLISTED = SimpleNamespace(id="crf_legacy", name="Ikat (old spelling)", status="LEGACY")
_FOLDED = SimpleNamespace(id="crf_merged", name="Bandha", status="MERGED")


@pytest.mark.parametrize("craft", [_UNLISTED, _FOLDED, None], ids=["legacy", "merged", "unknown"])
async def test_stage_one_refuses_a_craft_that_is_not_on_the_list(monkeypatch, craft):
    monkeypatch.setattr(dw, "db", _CraftListDb([c for c in (_UNLISTED, _FOLDED) if c]))
    entry = _setup_entry({"craftRef": craft.id if craft else "crf_missing", "craftName": "typed"})
    with pytest.raises(dw.HTTPException) as refused:
        await dw.derive_stage_craft_names([entry])
    assert refused.value.status_code == 422
    assert refused.value.detail["code"] == "CRAFT_NOT_IN_LIST"
