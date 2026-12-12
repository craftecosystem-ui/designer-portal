from __future__ import annotations

import asyncio
import json
import re
import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest
from conftest import needs_db

from app.services import coverage, cross_portal_codes, lgd
from app.services.cross_portal_client import PeerUnavailable

BARMER = lgd.district_lgd("Rajasthan", "Barmer")
RAJASTHAN = lgd.state_lgd("Rajasthan")
GUJARAT = lgd.state_lgd("Gujarat")
AJRAKH = cross_portal_codes.shared_craft_code("Ajrakh")


def _loc(state: str | None, district: str | None, pin: tuple[float, float] | None = None) -> Any:
    return SimpleNamespace(
        id=f"loc-{state}-{district}-{pin}",
        state=state,
        district=district,
        subjectLatitude=pin[1] if pin else None,
        subjectLongitude=pin[0] if pin else None,
    )


def _dw(i: int, state: str, district: str, *, kind: str = "DESIGN_PROTOTYPE_DEVELOPMENT", craft: str = "Ajrakh",
        start: datetime | None = None, cluster: str | None = "Barmer Ajrakh") -> Any:
    return SimpleNamespace(
        id=f"dw{i}",
        title=f"Workshop {i}",
        state=state,
        district=district,
        workshopKind=kind,
        craftName=craft,
        clusterName=cluster,
        startDate=start or datetime(2025, 6, 1, tzinfo=UTC),
        createdAt=datetime(2025, 5, 1, tzinfo=UTC),
    )


def _plan(i: int, state: str, district: str, year: int = 2026, craft: str = "Ajrakh") -> Any:
    return SimpleNamespace(
        id=f"plan{i}",
        planYear=year,
        workshopNo=f"P{i}",
        plannedTitle=None,
        workshopKind="DESIGN_PROTOTYPE_DEVELOPMENT",
        craftName=craft,
        clusterName=None,
        state=state,
        district=district,
        designWorkshopId=None,
    )


def _corpus(**kwargs: Any) -> coverage.Corpus:
    corpus = coverage.Corpus()
    for key, value in kwargs.items():
        setattr(corpus, key, value)
    return corpus


def _barmer_corpus() -> coverage.Corpus:
    barmer = _loc("Rajasthan", "Barmer")
    pinned = _loc("Rajasthan", "Jaipur", (75.8, 26.9))
    return _corpus(
        locations={barmer.id: barmer, pinned.id: pinned},
        craft_codes_by_id={"c-ajrakh": AJRAKH, "c-none": None},
        workshop_codes={"w1": {AJRAKH}},
        design_workshops=[_dw(1, "Rajasthan", "Barmer"), _dw(2, "Rajasthan", "Barmer", kind="SKILL_UPGRADATION")],
        plans=[_plan(1, "Rajasthan", "Barmer"), _plan(2, "Gujarat", "Kutch")],
        field_rows={
            "artisans": [
                {"id": "a1", "name": "Ishaq", "locationId": barmer.id, "place": "Barmer", "craftId": "c-ajrakh",
                 "createdAt": "2025-07-01T00:00:00Z"},
                {"id": "a2", "name": "Nobody", "locationId": None, "place": "Atlantis", "craftId": None,
                 "createdAt": "2025-07-01T00:00:00Z"},
            ],
            "workshops": [
                {"id": "w1", "title": "Field workshop", "locationId": pinned.id, "place": "Jaipur",
                 "date": "2024-12-01T00:00:00Z", "startDate": None, "createdAt": "2024-12-01T00:00:00Z"},
            ],
            "products": [
                {"id": "p1", "productName": "Stole", "locationId": barmer.id, "place": "", "craftId": "c-ajrakh",
                 "createdAt": "2025-08-01T00:00:00Z"},
            ],
            "tools": [],
            "media": [
                {"id": "m1", "originalFilename": "a.jpg", "locationId": barmer.id, "craftId": None,
                 "createdAt": "2025-08-01T00:00:00Z"},
            ],
        },
    )


def _unit(payload: dict[str, Any], district: int | None) -> dict[str, Any]:
    return next(u for u in payload["units"] if u["districtLgd"] == district)


def _payload(corpus: coverage.Corpus, filters: coverage.Filters | None = None, *, admin: bool = False) -> dict:
    fold = coverage.fold_corpus(corpus, filters or coverage.Filters())
    return coverage.build_payload(fold, is_admin=admin, boundaries={"shapesVersion": "x"}, catalogue={})


def test_planned_and_held_are_never_added_together():
    barmer = _unit(_payload(_barmer_corpus()), BARMER)
    assert barmer["counts"]["designWorkshops"] == 2 and barmer["counts"]["plannedWorkshops"] == 1


FORBIDDEN_KEY = re.compile(r'"(aadhaar\w*|pehchan\w*|phone\w*|address\w*|village|pincode|street)"', re.IGNORECASE)


def test_no_payload_carries_identity_or_address_keys():
    corpus = _barmer_corpus()
    corpus.field_rows["artisans"][0].update({"aadhaarNumber": "123412341234", "phone": "9999999999"})
    payload = _payload(corpus, admin=True)
    fold = coverage.fold_corpus(corpus, coverage.Filters())
    stubs = {bucket: {str(key): rows for key, rows in units.items()} for bucket, units in fold.stubs.items()}
    for text in (json.dumps(payload, default=str), json.dumps(stubs, default=str)):
        assert not FORBIDDEN_KEY.search(text)
        assert "123412341234" not in text and "9999999999" not in text
    for columns in coverage.FIELD_COLUMNS.values():
        assert not any(FORBIDDEN_KEY.search(f'"{c}"') for c in columns)


def _settings(**overrides: Any) -> Any:
    values = {
        "cross_portal_coverage_enabled": True,
        "cross_portal_token": "t" * 40,
        "field_repository_api_url": "https://fr.example/api",
        "field_repository_web_url": "https://fr.example",
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def _run_peer(monkeypatch: pytest.MonkeyPatch, behaviour: Any, filters: coverage.Filters) -> dict[str, Any]:
    async def fake_peer_call(settings: Any, method: str, path: str, **kwargs: Any):
        assert (method, path) == ("GET", "/coverage")
        assert kwargs["gate"] is coverage.coverage_peer_active
        if isinstance(behaviour, Exception):
            raise behaviour
        return 200, behaviour

    monkeypatch.setattr("app.services.cross_portal_client.peer_call", fake_peer_call)
    coverage.PEER_CACHE.clear()
    coverage.FOLD_CACHE.clear()
    corpus = _barmer_corpus()

    async def fake_corpus(_user: Any) -> coverage.Corpus:
        return corpus

    monkeypatch.setattr(coverage, "load_corpus", fake_corpus)
    user = SimpleNamespace(id="u-peer", role="MINISTRY_ADMIN")
    return asyncio.run(coverage.coverage(user, filters, settings=_settings(), is_admin=False))


def test_peer_timeout_and_bad_signature_are_unavailable(monkeypatch: pytest.MonkeyPatch):
    for failure in (PeerUnavailable("timeout"), PeerUnavailable("bad signature")):
        payload = _run_peer(monkeypatch, failure, coverage.Filters(peer=True))
        assert payload["peer"]["status"] == "UNAVAILABLE"
        assert _unit(payload, BARMER)["peer"] is None
        assert _unit(payload, BARMER)["counts"]["designWorkshops"] == 2


def test_peer_is_off_without_the_flag_token_or_address():
    assert coverage.coverage_peer_active(_settings())
    assert not coverage.coverage_peer_active(_settings(cross_portal_coverage_enabled=False))
    assert not coverage.coverage_peer_active(_settings(cross_portal_token="short"))
    assert not coverage.coverage_peer_active(_settings(field_repository_api_url=""))
    status, answer = asyncio.run(
        coverage.fetch_peer(_settings(cross_portal_coverage_enabled=False), coverage.Filters(peer=True), None)
    )
    assert (status, answer) == ("OFF", None)


def _auth(user_id: str) -> dict[str, str]:
    from app.core.security import create_access_token

    return {"Authorization": f"Bearer {create_access_token(subject=user_id)}"}


ROLES = {
    "ma": "MINISTRY_ADMIN",
    "master": "MASTER_ADMIN",
    "rd": "REGIONAL_DIRECTOR",
    "ad": "ASSISTANT_DIRECTOR",
    "designer": "DESIGNER",
    "admin": "ADMIN",
}


@pytest.fixture(scope="module")
def doors():
    from fastapi.testclient import TestClient

    from app.core.db import connect_db, db
    from app.core.security import hash_password
    from app.main import app

    stamp = uuid.uuid4().hex[:8]
    raw_state = f"Marwar {stamp}"
    facts: dict[str, Any] = {"users": {}}

    async def seed() -> None:
        await connect_db()
        try:
            for key, role in ROLES.items():
                email = f"coverage-{key}-{stamp}@example.org"
                user = await db.user.create(
                    data={"email": email, "name": f"Coverage {key}", "role": role,
                          "passwordHash": hash_password("coverage-test-password")}
                )
                await db.accessroster.create(
                    data={"email": email, "status": "ACTIVE", "admitRole": role, "joinedAt": datetime.now(UTC),
                          "notes": "Seeded by tests/test_map_coverage.py."}
                )
                facts["users"][key] = user.id
            await db.regionaldirectorstate.create(
                data={"userId": facts["users"]["rd"], "state": "Gujarat", "assignedById": facts["users"]["ma"]}
            )
            for state, district in (("Rajasthan", "Barmer"), ("Gujarat", "Kachchh"), (raw_state, "Somewhere")):
                await db.designworkshop.create(
                    data={"title": f"Coverage {stamp} {district}", "state": state, "district": district,
                          "workshopKind": "DESIGN_PROTOTYPE_DEVELOPMENT", "craftName": "Ajrakh",
                          "createdById": facts["users"]["master"]}
                )
            await db.annualplanentry.create(
                data={"planYear": 2093, "workshopNo": f"COV/{stamp}", "workshopNoKey": f"COV/{stamp}".upper(),
                      "state": "Gujarat", "district": "Kachchh", "craftName": "Ajrakh"}
            )
        finally:
            await db.disconnect()

    asyncio.run(seed())
    coverage.clear_caches()
    users = facts["users"]
    answers: dict[str, Any] = {}
    with TestClient(app) as client:

        def call(method: str, path: str, actor: str, **kwargs: Any) -> Any:
            return client.request(method, f"/api/map{path}", headers=_auth(users[actor]), **kwargs)

        for actor in ROLES:
            answers[f"coverage-{actor}"] = call("GET", "/coverage", actor)
            answers[f"unmatched-{actor}"] = call("GET", "/coverage/unmatched", actor)
        body = {"rawState": raw_state, "rawDistrict": "Somewhere", "stateLgd": RAJASTHAN, "districtLgd": BARMER}
        answers["alias-designer"] = call("POST", "/coverage/aliases", "designer", json=body)
        answers["alias-admin"] = call("POST", "/coverage/aliases", "admin", json={**body, "stateLgd": GUJARAT})
        answers["alias-wrong-state"] = call("POST", "/coverage/aliases", "ma", json={**body, "stateLgd": GUJARAT})
        answers["alias-ok"] = call("POST", "/coverage/aliases", "ma", json=body)
        answers["alias-again"] = call("POST", "/coverage/aliases", "master", json=body)
        answers["unmatched-after"] = call("GET", "/coverage/unmatched", "master")
        answers["records"] = call("GET", f"/coverage/units/{RAJASTHAN}/{BARMER}/records", "ma")
        answers["records-bad"] = call("GET", f"/coverage/units/{GUJARAT}/{BARMER}/records", "ma")
        alias_id = answers["alias-ok"].json().get("id") if answers["alias-ok"].status_code == 201 else None
        answers["delete-designer"] = call("DELETE", f"/coverage/aliases/{alias_id}", "designer")
        answers["delete-ok"] = call("DELETE", f"/coverage/aliases/{alias_id}", "master")

    async def read_back() -> None:
        await connect_db()
        try:
            facts["revisions"] = await db.recordrevision.find_many(
                where={"recordType": "geoalias", "recordId": alias_id or "-"}
            )
            facts["alias_left"] = await db.geoalias.find_unique(where={"id": alias_id or "-"})
        finally:
            await db.disconnect()

    asyncio.run(read_back())
    coverage.clear_caches()
    return {"answers": answers, "facts": facts, "raw_state": raw_state, "stamp": stamp}


@needs_db
def test_only_the_ministry_reads_the_coverage_map(doors):
    answers = doors["answers"]
    for actor in ("ma", "master", "rd", "ad"):
        assert answers[f"coverage-{actor}"].status_code == 200, actor
    for actor in ("designer", "admin"):
        assert answers[f"coverage-{actor}"].status_code == 403, actor


@needs_db
def test_a_regional_director_sees_only_their_states(doors):
    units = doors["answers"]["coverage-rd"].json()["units"]
    assert units and {u["stateLgd"] for u in units} == {GUJARAT}
    gaps = doors["answers"]["coverage-rd"].json()["gaps"]
    assert {row["stateLgd"] for row in gaps["districtsWithoutWorkshop"]["byState"]} <= {GUJARAT}
    everything = doors["answers"]["coverage-ma"].json()["units"]
    assert {RAJASTHAN, GUJARAT} <= {u["stateLgd"] for u in everything}


@needs_db
def test_only_the_content_admins_map_places(doors):
    answers = doors["answers"]
    for actor in ("ma", "master", "admin"):
        assert answers[f"unmatched-{actor}"].status_code == 200, actor
    for actor in ("rd", "ad", "designer"):
        assert answers[f"unmatched-{actor}"].status_code == 403, actor
    assert answers["alias-designer"].status_code == 403
    assert answers["alias-admin"].status_code == 422
    assert answers["delete-designer"].status_code == 403
    raw = doors["raw_state"]
    before = answers["unmatched-ma"].json()["items"]
    assert any(item["rawState"] == raw for item in before)
    after = answers["unmatched-after"].json()["items"]
    assert not any(item["rawState"] == raw for item in after)


@needs_db
def test_alias_writes_are_checked_and_audited(doors):
    answers = doors["answers"]
    assert answers["alias-wrong-state"].status_code == 422
    assert answers["alias-ok"].status_code == 201
    assert answers["alias-ok"].json()["districtLgd"] == BARMER
    assert answers["alias-again"].status_code == 409
    assert answers["delete-ok"].status_code == 204
    assert doors["facts"]["alias_left"] is None
    assert len(doors["facts"]["revisions"]) == 2
