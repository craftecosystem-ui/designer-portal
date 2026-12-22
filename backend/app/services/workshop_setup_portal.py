from __future__ import annotations

from typing import Any
from uuid import uuid4

from app.core.db import db
from app.core.deps import get_value, has_rank
from app.questionnaire import forms as unified_forms, library
from app.services.questionnaire_forms import load_question_set
from app.services.records import contains

SETUP_REFUSAL = (
    "Field visits are set up by the ministry: a Ministry Admin, an admin or the master admin. "
    "Ask one of them to set up the visit and add you to its team."
)


def may_set_up(user: Any) -> bool:
    return has_rank(user, "MINISTRY_ADMIN")


QUESTIONNAIRES_MAX = 500


async def _tables(client: Any) -> Any:
    return unified_forms.tables(client, await unified_forms.authoring_unified(client))


async def cloneable_questionnaires(user: Any, *, search: str | None = None) -> tuple[list[dict[str, Any]], int]:
    where: dict[str, Any] = {"deletedAt": None, "isActive": True}
    if search and search.strip():
        where["title"] = contains(search.strip())
    total = await db.questionnaire.count(where=where)
    rows = await db.questionnaire.find_many(
        where=where,
        order=[{"title": "asc"}, {"id": "asc"}],
        take=QUESTIONNAIRES_MAX,
    )
    ids = [row.id for row in rows]
    unified = await library.counts_for(ids)
    legacy_ids = [qid for qid in ids if not unified.get(qid, {}).get("sections")]
    legacy: dict[str, int] = {}
    if legacy_ids:
        groups = await db.questionnaireformsection.group_by(
            by=["questionnaireId"], count=True, where={"questionnaireId": {"in": legacy_ids}, "isActive": True}
        )
        legacy = {str(g["questionnaireId"]): int(g["_count"]["_all"]) for g in groups}
    return [
        {
            "id": row.id,
            "title": row.title,
            "sections": unified.get(row.id, {}).get("sections") or legacy.get(row.id, 0),
            "isShared": bool(row.isShared),
        }
        for row in rows
    ], total


async def questionnaire_exists(questionnaire_id: str) -> bool:
    row = await db.questionnaire.find_unique(where={"id": questionnaire_id})
    return row is not None and row.deletedAt is None and bool(row.isActive)


async def clone_questionnaire(source_id: str, user: Any, *, title: str | None, client: Any) -> str:
    form = await load_question_set(source_id)
    if form is None:
        raise LookupError(source_id)
    created = await library.create_form(
        user,
        title=(title or "").strip() or f"{form['title']} (copy)",
        description=form["description"],
        kind=form["kind"],
        client=client,
    )
    await library.write_structure(created.id, form["sections"], tables=await _tables(client), client=client)
    return str(created.id)


async def build_questionnaire(user: Any, *, title: str, sections: list[dict[str, Any]], client: Any) -> str:
    created = await library.create_form(user, title=title, description=None, kind=None, client=client)
    await library.write_structure(created.id, sections, tables=await _tables(client), client=client)
    return str(created.id)


async def attached_questionnaire(workshop_id: str, *, client: Any) -> str | None:
    row = await client.questionnairebinding.find_first(
        where={"workshopId": workshop_id, "isPrimary": True}, order={"createdAt": "asc"}
    )
    return str(row.questionnaireId) if row is not None else None


async def attach_questionnaire(workshop_id: str, questionnaire_id: str, user: Any, *, client: Any) -> None:
    await client.questionnairebinding.create(
        data={
            "id": uuid4().hex,
            "questionnaireId": questionnaire_id,
            "workshopId": workshop_id,
            "isPrimary": True,
            "createdById": str(get_value(user, "id")),
        }
    )
