from __future__ import annotations

from typing import Any

from fastapi import HTTPException

from app.core.db import db
from app.core.deps import can_run_design_workshops, is_content_admin
from app.services import design_workshops, dictation_consent
from app.services.questionnaire_forms import visible_questionnaire_where

DESIGN_WORKSHOP = "DESIGN_WORKSHOP"
SCOPE_KINDS: tuple[str, ...] = (DESIGN_WORKSHOP,)

_SECTIONS_SQL = (
    'SELECT "id", "title", "sortOrder" FROM "QuestionnaireSection" WHERE "questionnaireId" = $1 AND "isActive" '
    'ORDER BY "sortOrder", "id"'
)
_FORM_SECTIONS_SQL = (
    'SELECT "id", "title", "sortOrder" FROM "QuestionnaireFormSection" WHERE "questionnaireId" = $1 AND "isActive" '
    'ORDER BY "sortOrder", "id"'
)


async def scope_label(kind: str, scope_id: str, viewer: Any) -> str | None:
    if kind != DESIGN_WORKSHOP:
        return None
    try:
        record = await design_workshops.load_workshop_or_404(scope_id, viewer)
    except HTTPException:
        return None
    if record.deletedAt is not None:
        return None
    return str(getattr(record, "title", "") or "").strip()


def _visible_where(viewer: Any) -> dict[str, Any]:
    if is_content_admin(viewer):
        return {"deletedAt": None}
    uid = str(getattr(viewer, "id", "") or "")
    reach: list[dict[str, Any]] = [{"createdById": uid}]
    if can_run_design_workshops(viewer):
        reach.append({"viewers": {"some": {"userId": uid}}})
    return {"deletedAt": None, "OR": reach}


async def scope_labels(kind: str, ids: list[str], viewer: Any) -> dict[str, str]:
    if kind != DESIGN_WORKSHOP or not ids:
        return {}
    rows = await db.designworkshop.find_many(where={"AND": [{"id": {"in": ids}}, _visible_where(viewer)]})
    return {str(r.id): str(r.title or "").strip() for r in rows}


def media_clause(kind: str, alias: str, one: str) -> str:
    if kind != DESIGN_WORKSHOP:
        return "FALSE"
    tag = dictation_consent.MEDIA_TAG.lower().replace("'", "")
    return (
        f'({alias}."designWorkshopId" = {one} OR (lower(coalesce({alias}."linkedRecordType", \'\')) = \'{tag}\' '
        f'AND {alias}."linkedRecordId" = {one}) OR {alias}."questionnaireInterviewId" IN '
        f'(SELECT qi."id" FROM "QuestionnaireInterview" qi WHERE qi."designWorkshopId" = {one} '
        'AND qi."deletedAt" IS NULL))'
    )


def answer_clause(kind: str, one: str) -> str:
    if kind != DESIGN_WORKSHOP:
        return "FALSE"
    return f'si."designWorkshopId" = {one}'


async def export_fields(kind: str, scope_id: str) -> dict[str, Any]:
    if kind != DESIGN_WORKSHOP:
        return {}
    record = await db.designworkshop.find_unique(where={"id": scope_id}, include={"craft": True})
    if record is None:
        return {}
    craft = getattr(record, "craft", None)
    return {
        "place": record.district or record.state or None,
        "craft": getattr(craft, "name", None),
        "subject": record.workshopCode or record.title,
    }


async def scope_options(kind: str, text: str, limit: int, viewer: Any) -> list[dict[str, Any]]:
    if kind != DESIGN_WORKSHOP:
        return []
    where = _visible_where(viewer)
    if text:
        where = {"AND": [where, {"title": {"contains": text, "mode": "insensitive"}}]}
    rows = await db.designworkshop.find_many(where=where, order=[{"startDate": "desc"}, {"title": "asc"}], take=limit)
    return [{"id": r.id, "label": r.title, "sub": r.workshopCode or r.clusterName} for r in rows]


async def questionnaire_options(text: str, limit: int, viewer: Any) -> list[dict[str, Any]]:
    where: dict[str, Any] = {"deletedAt": None}
    if text:
        where["title"] = {"contains": text, "mode": "insensitive"}
    if not is_content_admin(viewer):
        where = {"AND": [where, visible_questionnaire_where(viewer)]}
    rows = await db.questionnaire.find_many(where=where, order=[{"sortOrder": "asc"}, {"title": "asc"}], take=limit)
    return [{"id": r.id, "label": r.title, "sub": None} for r in rows]


async def questionnaire_title(questionnaire_id: str, viewer: Any) -> str | None:
    where: dict[str, Any] = {"id": questionnaire_id, "deletedAt": None}
    if not is_content_admin(viewer):
        where = {"AND": [where, visible_questionnaire_where(viewer)]}
    row = await db.questionnaire.find_first(where=where)
    return str(row.title or "").strip() if row is not None else None


async def active_sections(questionnaire_id: str) -> list[dict[str, Any]]:
    rows = await db.query_raw(_SECTIONS_SQL, questionnaire_id)
    if not rows:
        rows = await db.query_raw(_FORM_SECTIONS_SQL, questionnaire_id)
    return [{"id": str(r["id"]), "title": str(r.get("title") or "").strip()} for r in rows]
