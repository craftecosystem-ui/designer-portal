from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime
from typing import Any

import pytest
from conftest import needs_db

from app.core.db import db
from app.core.security import create_access_token, hash_password
from app.services import credential_links

pytestmark = [needs_db]

ROLES = {
    "ad": "ASSISTANT_DIRECTOR",
    "ma": "MINISTRY_ADMIN",
}


def _auth(user_id: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject=user_id)}"}


@pytest.fixture(scope="module")
def world():
    from fastapi.testclient import TestClient

    from app.main import app

    stamp = uuid.uuid4().hex[:8]
    facts: dict[str, Any] = {"stamp": stamp, "users": {}}

    async def seed() -> None:
        await db.connect()
        try:
            for key, role in ROLES.items():
                email = f"reissue-{key}-{stamp}@example.org"
                user = await db.user.create(
                    data={
                        "email": email,
                        "name": f"Reissue {key} {stamp}",
                        "role": role,
                        "passwordHash": hash_password("reissue-test-password"),
                    }
                )
                await db.accessroster.create(
                    data={
                        "email": email,
                        "status": "ACTIVE",
                        "admitRole": role,
                        "joinedAt": datetime.now(UTC),
                        "notes": "Seeded by tests/test_sanction_reissue_codesigner.py.",
                    }
                )
                facts["users"][key] = user.id
            existing = await db.user.create(
                data={
                    "email": f"reissue-existing-{stamp}@example.org",
                    "name": f"Existing {stamp}",
                    "role": "DESIGNER",
                    "passwordHash": hash_password("reissue-test-password"),
                }
            )
            facts["existing_email"] = existing.email
            facts["existing_id"] = existing.id
        finally:
            await db.disconnect()

    asyncio.run(seed())

    with TestClient(app) as client:
        body = {
            "sanctionOrderNo": f"SO/REISSUE/{stamp}",
            "sanctionOrderDate": "2026-04-01",
            "sanctionAmount": "125000.00",
            "designerName": f"Lead {stamp}",
            "designerEmail": f"reissue-lead-{stamp}@example.org",
            "coDesigners": [
                {"name": f"Co two {stamp}", "email": f"reissue-co2-{stamp}@example.org"},
                {"name": f"Co three {stamp}", "email": f"reissue-co3-{stamp}@example.org"},
                {"name": f"Existing {stamp}", "email": facts["existing_email"]},
            ],
        }
        created = client.post("/api/sanction-orders", json=body, headers=_auth(facts["users"]["ad"]))
        facts["create"] = created

    order = created.json()["sanctionOrder"] if created.status_code == 201 else None
    facts["order"] = order
    team = {d["designerEmail"]: d["designerUserId"] for d in (order or {}).get("designers", [])}
    facts["co2"] = team.get(f"reissue-co2-{stamp}@example.org")
    facts["co3"] = team.get(f"reissue-co3-{stamp}@example.org")

    async def reshape() -> None:
        await db.connect()
        try:
            if facts["co2"]:
                await db.user.update(
                    where={"id": facts["co2"]}, data={"role": "REGIONAL_DIRECTOR"}
                )
            if facts["co3"]:
                await db.user.update(where={"id": facts["co3"]}, data={"authProvider": "GOOGLE"})
        finally:
            await db.disconnect()

    asyncio.run(reshape())

    answers: dict[str, Any] = {}
    budget = credential_links.ISSUE_BUDGET
    credential_links.ISSUE_BUDGET = 50
    try:
        _act(app, facts, order, answers)
    finally:
        credential_links.ISSUE_BUDGET = budget
    facts["answers"] = answers
    yield facts


def _act(app: Any, facts: dict[str, Any], order: Any, answers: dict[str, Any]) -> None:
    from fastapi.testclient import TestClient

    with TestClient(app) as client:
        oid = (order or {}).get("id", "missing")

        def reissue(actor: str, designer: str | None) -> Any:
            query = f"?designerUserId={designer}" if designer else ""
            return client.post(
                f"/api/sanction-orders/{oid}/credential-link{query}",
                headers=_auth(facts["users"][actor]),
            )

        answers["co2-by-ad"] = reissue("ad", facts["co2"])
        answers["co2-by-ma"] = reissue("ma", facts["co2"])
        answers["co3-google"] = reissue("ma", facts["co3"])
        answers["existing"] = reissue("ma", facts["existing_id"])


def test_a_co_designer_promoted_to_the_officers_tier_or_above_is_refused(world) -> None:
    by_ad = world["answers"]["co2-by-ad"]
    assert by_ad.status_code == 422, by_ad.text
    assert "senior to the officer" in by_ad.json()["detail"]
    assert world["answers"]["co2-by-ma"].status_code == 200


def test_a_co_designer_who_signs_in_with_google_gets_no_link(world) -> None:
    reply = world["answers"]["co3-google"]
    assert reply.status_code == 422
    assert "Google" in reply.json()["detail"]


def test_an_account_the_order_did_not_create_gets_nothing(world) -> None:
    reply = world["answers"]["existing"]
    assert reply.status_code == 422
    assert "did not create" in reply.json()["detail"]
