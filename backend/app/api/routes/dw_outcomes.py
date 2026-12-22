from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends

from app.core.deps import get_current_user
from app.schemas.dw_outcomes import OutcomeFollowUpSave, OutcomePhotosFile
from app.services import dw_outcomes

router = APIRouter(prefix="/design-workshops", tags=["design-workshops"])

Checkpoint = Literal["MONTH_3", "MONTH_6", "MONTH_12"]


@router.get("/{workshop_id}/outcomes")
async def read_outcomes(workshop_id: str, current_user: Any = Depends(get_current_user)) -> dict[str, Any]:
    return await dw_outcomes.outcomes_payload(workshop_id, current_user)


@router.put("/{workshop_id}/outcomes/{checkpoint}")
async def save_outcome(
    workshop_id: str,
    checkpoint: Checkpoint,
    payload: OutcomeFollowUpSave,
    current_user: Any = Depends(get_current_user),
) -> dict[str, Any]:
    return await dw_outcomes.save_follow_up(workshop_id, checkpoint, payload, current_user)


@router.post("/{workshop_id}/outcomes/{checkpoint}/photos")
async def file_outcome_photos(
    workshop_id: str,
    checkpoint: Checkpoint,
    payload: OutcomePhotosFile,
    current_user: Any = Depends(get_current_user),
) -> dict[str, Any]:
    return await dw_outcomes.file_photos(workshop_id, checkpoint, payload.mediaIds, current_user)
