from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any

import pytest

from app.services.data_explorer import overview
from app.services.datareport.contract import Link, ReportContext, ReportOptions
from app.services.datareport.sheets import (
    extras_audit,
    extras_changes,
    extras_common,
    extras_coverage,
    extras_everything,
    extras_map,
    extras_peer,
)

NOW = datetime(2026, 11, 5, 12, 0, tzinfo=UTC)
EARLIER = NOW - timedelta(days=3)
SHA = "ab" * 32
class Links:
    def download(self, media_id: str) -> str:
        return f"https://portal.example/d/{media_id}"

    def open_media(self, media_id: str) -> str:
        return f"https://portal.example/m/{media_id}"

    def open_record(self, kind: str, record_id: str) -> str:
        return f"https://portal.example/r/{kind}/{record_id}"

    def play_from(self, media_id: str, start_ms: int) -> str:
        return f"https://portal.example/m/{media_id}?t={start_ms}"

    def transcript_file(self, media_id: str, fmt: str) -> str:
        return f"https://portal.example/t/{media_id}.{fmt}"

    def section(self, interview_id: str, section_code: str) -> str:
        return f"https://portal.example/s/{interview_id}/{section_code}"

    def data_folder(self, path: str) -> str:
        return f"https://portal.example/data?path={path}"

    async def bundle(self, label: str, media_ids: list[str]) -> str:
        return "https://portal.example/b/1"


def _q(qid: str, code: str, title: str, prompt: str) -> Any:
    return SimpleNamespace(id=qid, sectionCode=code, sectionTitle=title, prompt=prompt, lineageId=None)


QUESTIONS = [_q("q1", "A", "About", "Name?"), _q("q2", "A", "About", "Age?"), _q("q3", "B", "Craft", "Tools?")]


def _material() -> dict[str, Any]:
    loc = SimpleNamespace(
        id="L1", latitude=26.8, longitude=75.5, subjectLatitude=None, subjectLongitude=None,
        district="Jaipur", state="Rajasthan", village="Bagru", placeName=None, address=None,
        pincode="303007", accuracy=12.0,
    )
    a1 = SimpleNamespace(
        id="a1", name="Kamla", craftId="c1", craft=SimpleNamespace(name="Dabu"), status="APPROVED",
        place="Bagru", locationId="L1", location=loc, createdById="u1", reviewedById="u2",
        reviewedAt=EARLIER, reviewNotes=None, recordedAt=EARLIER, createdAt=NOW - timedelta(days=10),
        updatedAt=NOW - timedelta(hours=1), aadhaarFingerprint="f" * 64, notes="Dabu printer",
    )
    a2 = SimpleNamespace(
        id="a2", name="Asha", craftId=None, craft=None, status="PENDING", place="Sanganer",
        locationId=None, location=None, createdById="u1", createdAt=NOW - timedelta(days=10),
        updatedAt=NOW - timedelta(days=10),
    )
    interview = SimpleNamespace(
        id="i1", title="Sitting 1", createdAt=EARLIER, updatedAt=EARLIER, status="PENDING",
        artisans=[SimpleNamespace(artisanId="a1")],
        responses=[
            SimpleNamespace(questionId="q1", answerText="Kamla", question=QUESTIONS[0]),
            SimpleNamespace(questionId="q3", answerText="Block", question=QUESTIONS[2]),
            SimpleNamespace(questionId="q2", answerText="  ", question=QUESTIONS[1]),
        ],
    )
    media = [
        SimpleNamespace(
            id="m1", originalFilename="talk.m4a", mediaType="AUDIO", sizeBytes=1000, artisanId="a1",
            recordedAt=NOW - timedelta(days=1), createdAt=NOW - timedelta(hours=2), uploadedById="u1",
            linkedRecordType=None, linkedRecordId=None, productId=None, toolId=None,
            questionnaireInterviewId=None,
        ),
        SimpleNamespace(
            id="m2", originalFilename="cloth.jpg", mediaType="IMAGE", sizeBytes=500, artisanId=None,
            recordedAt=NOW - timedelta(days=2), createdAt=NOW - timedelta(days=9), uploadedById="u1",
            linkedRecordType="artisan", linkedRecordId="a2", productId=None, toolId=None,
            questionnaireInterviewId=None,
        ),
    ]
    return {"artisans": [a1, a2], "interviews": [interview], "media": media, "workshops": []}


class Delegate:
    def __init__(self, rows: list[Any] | None = None, unique: Any = None) -> None:
        self.rows = rows or []
        self.unique = unique
        self.upserts: list[dict[str, Any]] = []

    async def find_many(self, **kwargs: Any) -> list[Any]:
        where = kwargs.get("where") or {}
        ids = None
        for key in ("id", "recordId", "artisanId"):
            if isinstance(where.get(key), dict):
                ids = set(where[key]["in"])
        if ids is None:
            return list(self.rows)
        return [r for r in self.rows if {getattr(r, "id", None), getattr(r, "recordId", None), getattr(r, "artisanId", None)} & ids]

    async def find_unique(self, **kwargs: Any) -> Any:
        where = kwargs["where"]["userId_path"]
        return self.unique(where["path"]) if callable(self.unique) else self.unique

    async def upsert(self, **kwargs: Any) -> Any:
        self.upserts.append(kwargs)
        return None


def _fake_db(visits: dict[str, datetime] | None = None, links: list[Any] | None = None) -> Any:
    visits = visits or {}

    async def query_raw(sql: str, *args: Any) -> list[dict[str, Any]]:
        if '"talkMs"' in sql:
            return [
                {"id": "m1", "mediaType": "AUDIO", "transcriptStatus": "COMPLETED", "hasText": True,
                 "translating": False, "contentSha256": None, "checksum": SHA.upper(), "talkMs": 65000,
                 "locationId": None, "shaVerifiedAt": EARLIER},
                {"id": "m2", "mediaType": "IMAGE", "transcriptStatus": None, "hasText": False,
                 "translating": False, "contentSha256": "cd" * 32, "checksum": None, "talkMs": 0,
                 "locationId": "L1"},
            ]
        if '"TranscriptVersion" v WHERE' in sql:
            return [{"mediaFileId": "m1", "createdAt": NOW - timedelta(hours=1), "translatedAt": None, "version": 2}]
        return []

    location = SimpleNamespace(
        id="L1", latitude=26.8, longitude=75.5, subjectLatitude=None, subjectLongitude=None,
        district="Jaipur", state="Rajasthan", village=None, placeName="Bagru", address=None,
        pincode=None, accuracy=None,
    )
    return SimpleNamespace(
        query_raw=query_raw,
        questionnairequestion=Delegate(QUESTIONS),
        user=Delegate([SimpleNamespace(id="u1", name="Ravi"), SimpleNamespace(id="u2", name="Meena")]),
        location=Delegate([location]),
        reviewlog=Delegate(
            [SimpleNamespace(id="r1", recordId="a1", recordType="ARTISAN", status="APPROVED", reviewerId="u2",
                             reason=None, notes="ok", createdAt=NOW - timedelta(hours=3))]
        ),
        recordrevision=Delegate(
            [SimpleNamespace(id="v1", recordId="a1", editedById="u1", createdAt=NOW - timedelta(hours=1),
                             changes={"notes": {"from": "a", "to": "b"}, "aadhaarFingerprint": "x"})]
        ),
        datafoldervisit=Delegate(unique=lambda path: SimpleNamespace(visitedAt=visits[path]) if path in visits else None),
        crossportalartisanlink=Delegate(links or []),
    )


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch) -> Any:
    def install(**kwargs: Any) -> Any:
        db = _fake_db(**kwargs)
        for module in (overview, extras_common, extras_coverage, extras_map, extras_changes, extras_audit, extras_peer):
            monkeypatch.setattr(module, "db", db)
        return db

    return install


def _ctx(portal: str = "designer", **options: Any) -> ReportContext:
    return ReportContext(
        portal=portal,
        user=SimpleNamespace(id="u1", email="ravi@example.org", role="ADMIN"),
        scope=None,
        path="by-workshop/w1",
        folder_name="Bagru",
        material={"records": _material()},
        options=ReportOptions(**options),
        links=Links(),
        t=lambda _key, default: default,
        data_version="v1",
        generated_at=NOW.isoformat(),
    )


async def test_everything_is_flat_and_keeps_secrets_out(fake: Any) -> None:
    fake()
    [sheet] = await extras_everything.build(_ctx())
    rows = list(sheet.rows)
    fields = {(r["recordId"], r["field"]) for r in rows}
    assert ("a1", "name") in fields and ("a1", "aadhaarFingerprint") not in fields
    assert ("i1", "Name?") in fields and ("i1", "Age?") not in fields
    assert ("a1", "location") not in fields and ("a1", "craft") not in fields
    assert ("m1", "download") in fields
    size = next(r for r in rows if (r["recordId"], r["field"]) == ("m1", "sizeBytes"))
    assert size["number"] == 1000 and size["source"] == "MediaFile.sizeBytes"


async def test_peer_sheet_off_and_on(fake: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    fake(links=[SimpleNamespace(artisanId="a1", remoteArtisanId="r9", matchedBy="PEHCHAN")])
    settings = SimpleNamespace()
    monkeypatch.setattr(extras_peer, "get_settings", lambda: settings)
    monkeypatch.setattr(extras_peer.cross_portal, "search_active", lambda _s: False)
    [sheet] = await extras_peer.build(_ctx())
    assert list(sheet.rows) == [] and "switched off" in (sheet.note or "")

    monkeypatch.setattr(extras_peer.cross_portal, "search_active", lambda _s: True)
    monkeypatch.setattr(extras_peer.us, "may_search_across", lambda _u: True)

    async def ask(_settings: Any, _user: Any, **kwargs: Any) -> tuple[str, dict[str, Any]]:
        assert kwargs["q"] == "Kamla"
        return extras_peer.us.STATUS_OK, {
            "groups": [
                {"type": "artisans", "items": [{"id": "r9", "title": "Kamla", "openUrl": "https://fr.example/a/r9"}]},
                {"type": "media", "items": [
                    {"id": "x1", "title": "Mine", "linkedArtisanIds": ["a1"], "recordDate": "2026-10-01T00:00:00+00:00"},
                    {"id": "x2", "title": "Someone else", "linkedArtisanIds": ["zz"]},
                ]},
            ]
        }

    async def keep(groups: list[Any]) -> list[Any]:
        return groups

    monkeypatch.setattr(extras_peer.us, "ask_peer", ask)
    monkeypatch.setattr(extras_peer, "_keep_consented", keep)
    [sheet] = await extras_peer.build(_ctx())
    titles = [r["title"] for r in sheet.rows]
    assert Link("Kamla", "https://fr.example/a/r9") in titles and "Mine" in titles
    assert "Someone else" not in titles
    assert all(r["matchedBy"] == "Pehchan" for r in sheet.rows)

    async def down(*_args: Any, **_kwargs: Any) -> tuple[str, dict[str, Any]]:
        return extras_peer.us.STATUS_UNAVAILABLE, {}

    monkeypatch.setattr(extras_peer.us, "ask_peer", down)
    [sheet] = await extras_peer.build(_ctx())
    assert list(sheet.rows) == [] and "couldn't be reached" in (sheet.note or "")
