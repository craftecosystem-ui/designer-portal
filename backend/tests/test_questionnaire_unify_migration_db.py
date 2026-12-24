from __future__ import annotations

import asyncio
import uuid

from conftest import DATABASE_URL, needs_db

pytestmark = needs_db


async def _client():
    from prisma import Prisma

    client = Prisma(datasource={"url": DATABASE_URL})
    await client.connect()
    return client


def test_attaching_a_form_binds_it_and_the_form_resolves(monkeypatch) -> None:
    from app.core import db as core_db
    from app.questionnaire import bindings

    async def go() -> None:
        client = await _client()
        monkeypatch.setattr(core_db, "db", client)
        tag = uuid.uuid4().hex[:10]
        try:
            await client.execute_raw('INSERT INTO "User" ("id", "email", "name", "updatedAt") VALUES ($1, $2, $3, now())',
                                     f"u{tag}", f"u{tag}@example.test", "Designer")
            for n, kind in ((1, "BASELINE"), (2, "BASELINE")):
                await client.execute_raw(
                    'INSERT INTO "DesignWorkshop" ("id", "title", "createdById", "workshopKind", "updatedAt") VALUES ($1, $2, $3, $4, now())',
                    f"dw{n}{tag}", f"Workshop {n} {tag}", f"u{tag}", f"{kind}{tag}",
                )
            await client.execute_raw(
                'INSERT INTO "Questionnaire" ("id", "title", "ownerId", "designWorkshopId", "kind", "updatedAt") '
                "VALUES ($1, $2, $3, $4, 'WORKSHOP_INTERVIEW', now())",
                f"f{tag}", f"Form {tag}", f"u{tag}", f"dw1{tag}",
            )
            bound = await client.query_raw('SELECT "designWorkshopId", "isPrimary" FROM "QuestionnaireBinding" WHERE "questionnaireId" = $1', f"f{tag}")
            assert [(b["designWorkshopId"], b["isPrimary"]) for b in bound] == [(f"dw1{tag}", False)]
            out = await bindings.resolve_for_workshop(design_workshop_id=f"dw1{tag}", client=client)
            assert (out["questionnaireId"], out["reason"]) == (f"f{tag}", "ONLY_BINDING")
            await client.execute_raw('UPDATE "Questionnaire" SET "designWorkshopId" = $2 WHERE "id" = $1', f"f{tag}", f"dw2{tag}")
            bound = await client.query_raw('SELECT "designWorkshopId" FROM "QuestionnaireBinding" WHERE "questionnaireId" = $1', f"f{tag}")
            assert [b["designWorkshopId"] for b in bound] == [f"dw2{tag}"]
            admin = type("U", (), {"id": f"u{tag}", "role": "ADMIN"})()
            await bindings.set_type_default(f"f{tag}", admin, design_workshop_kind=f"BASELINE{tag}", client=client)
            out = await bindings.resolve_for_workshop(design_workshop_id=f"dw1{tag}", client=client)
            assert (out["questionnaireId"], out["reason"]) == (f"f{tag}", "TYPE_DEFAULT")
            await bindings.set_type_default(None, admin, design_workshop_kind=f"BASELINE{tag}", client=client)
        finally:
            await client.disconnect()

    asyncio.run(go())
