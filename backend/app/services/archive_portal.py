from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from fastapi import HTTPException

from app.core.deps import is_content_admin as _is_content_admin
from app.services import design_workshops, dictation_consent, transcript_portal

logger = logging.getLogger(__name__)

DESIGN_WORKSHOP = "DESIGN_WORKSHOP"
SCOPE_KINDS: tuple[str, ...] = (DESIGN_WORKSHOP,)


def is_content_admin(user: Any) -> bool:
    return bool(_is_content_admin(user))


def may_see_spend(user: Any) -> bool:
    return transcript_portal.may_see_spend(user)


async def readable_ids(rows: list[Any], viewer: Any) -> set[str]:
    return await transcript_portal.readable_ids(rows, viewer)


async def may_send(media: Any) -> tuple[bool, str | None]:
    return await transcript_portal.may_send(media)


def scope_sql(kind: str, alias: str, bind: Callable[[Any], str], scope_id: str) -> str | None:
    if kind != DESIGN_WORKSHOP:
        return None
    workshop = bind(scope_id)
    tag = bind(dictation_consent.MEDIA_TAG.lower())
    return (
        f'({alias}."designWorkshopId" = {workshop} OR (lower(coalesce({alias}."linkedRecordType", \'\')) = {tag} '
        f'AND {alias}."linkedRecordId" = {workshop}) OR {alias}."questionnaireInterviewId" IN '
        f'(SELECT qi."id" FROM "QuestionnaireInterview" qi WHERE qi."designWorkshopId" = {workshop} '
        'AND qi."deletedAt" IS NULL))'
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
