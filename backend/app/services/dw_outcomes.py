from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from fastapi import HTTPException, status

from app.core.db import db
from app.core.deps import can_run_design_workshops
from app.schemas.dw_outcomes import OutcomeFollowUpSave
from app.services.design_workshop_oversight import load_overseen_workshop_or_404
from app.services.design_workshops import load_workshop_or_404
from app.services.dw_outcome_schedule import (
    CHECKPOINT_FOR_INTERVAL,
    CHECKPOINT_LABELS,
    CHECKPOINT_MONTHS,
    day_of,
    ensure_for_workshop,
    stored_day,
)
from app.services.stage_assist import group_rows
from app.services.stage_schema import enum_label

MEDIA_LINK = "dwOutcome"
READ_ONLY = "Only the workshop's designers and content admins can record outcomes."
NO_FOLLOW_UPS = "Add the workshop's end date to plan its follow-ups."
STALE = "This follow-up changed after you opened it. Reload it and save again."
UNKNOWN_PROTOTYPE = "A prototype in the list is not one of this workshop's prototypes."
UNKNOWN_ARTISAN = "An artisan in the list is not in the artisan records."
PHOTO_NOT_FOUND = "Photo not found."
PHOTO_FILED_ELSEWHERE = "That photo already belongs to another record."
PHOTO_ONLY = "Only photos can be added to a follow-up."
STAGE_ENTITIES = ("prototype", "participant", "finalProduct", "followUp")
FOLLOW_UP_INCLUDE: dict[str, Any] = {
    "recordedBy": True,
    "prototypes": {"order_by": {"createdAt": "asc"}},
    "events": {"order_by": {"createdAt": "asc"}},
    "incomes": {"order_by": {"createdAt": "asc"}},
}


@dataclass(frozen=True)
class OutcomeAccess:
    record: Any
    refusal: str | None

    @property
    def can_record(self) -> bool:
        return self.refusal is None


async def outcome_access(workshop_id: str, user: Any) -> OutcomeAccess:
    try:
        record = await load_workshop_or_404(workshop_id, user, for_edit=True, allow_when_frozen=True)
    except HTTPException as refused:
        if refused.status_code == status.HTTP_404_NOT_FOUND:
            return OutcomeAccess(await load_overseen_workshop_or_404(workshop_id, user), READ_ONLY)
        if refused.status_code not in (status.HTTP_403_FORBIDDEN, status.HTTP_409_CONFLICT):
            raise
        return OutcomeAccess(await load_workshop_or_404(workshop_id, user), str(refused.detail))
    if not can_run_design_workshops(user):
        return OutcomeAccess(record, READ_ONLY)
    return OutcomeAccess(record, None)


async def access_to_record(workshop_id: str, user: Any) -> OutcomeAccess:
    access = await outcome_access(workshop_id, user)
    if not access.can_record:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=access.refusal)
    return access


def money_text(value: Any) -> str | None:
    if value is None or value == "":
        return None
    try:
        return f"{Decimal(str(value)).quantize(Decimal('0.01'))}"
    except InvalidOperation:
        return None


def _day_text(value: Any) -> str | None:
    day = day_of(value)
    return day.isoformat() if day else None


def _moment_text(value: Any) -> str | None:
    return value.isoformat() if isinstance(value, datetime) else None


def _enum_text(value: Any) -> str:
    return str(getattr(value, "value", value) or "")


def follow_up_out(row: Any) -> dict[str, Any]:
    checkpoint = _enum_text(row.checkpoint)
    recorder = getattr(row, "recordedBy", None)
    return {
        "id": row.id,
        "checkpoint": checkpoint,
        "label": CHECKPOINT_LABELS.get(checkpoint, checkpoint),
        "dueOn": _day_text(row.dueOn),
        "status": _enum_text(row.status),
        "prototypeAdopted": row.prototypeAdopted,
        "unitsMade": row.unitsMade,
        "ordersCount": row.ordersCount,
        "ordersValue": money_text(row.ordersValue),
        "notes": row.notes,
        "recordedAt": _moment_text(row.recordedAt),
        "recordedByName": getattr(recorder, "name", None) if recorder else None,
        "remindedAt": _moment_text(row.remindedAt),
        "reminderCount": row.reminderCount,
        "version": row.version,
        "prototypes": [
            {
                "id": p.id,
                "stageEntryId": p.stageEntryId,
                "name": p.name,
                "adopted": p.adopted,
                "unitsMade": p.unitsMade,
            }
            for p in row.prototypes or []
        ],
        "events": [
            {
                "id": e.id,
                "kind": _enum_text(e.kind),
                "name": e.name,
                "place": e.place,
                "startsOn": _day_text(e.startsOn),
                "endsOn": _day_text(e.endsOn),
                "ordersCount": e.ordersCount,
                "salesValue": money_text(e.salesValue),
            }
            for e in row.events or []
        ],
        "incomes": [
            {
                "id": i.id,
                "artisanId": i.artisanId,
                "artisanName": i.artisanName,
                "monthlyIncomeBefore": money_text(i.monthlyIncomeBefore),
                "monthlyIncomeNow": money_text(i.monthlyIncomeNow),
                "note": i.note,
            }
            for i in row.incomes or []
        ],
    }


def _row_keys(row: dict[str, Any]) -> set[str]:
    return {str(v) for k in ("_entryId", "_clientKey") if (v := row.get(k))}


def stage_report(collections: dict[str, list[dict[str, Any]]]) -> dict[str, list[dict[str, Any]]]:
    products = {
        key: str(p.get("name") or p.get("productCode") or "")
        for p in collections.get("finalProduct", [])
        for key in _row_keys(p)
    }
    from_report = []
    for f in collections.get("followUp", []):
        interval = str(f.get("interval") or "")
        adoption = str(f.get("adoptionStatus") or "")
        from_report.append(
            {
                "product": products.get(str(f.get("productRef") or ""), ""),
                "interval": interval,
                "intervalLabel": enum_label("FOLLOWUP_INTERVAL", interval) if interval else "",
                "checkpoint": CHECKPOINT_FOR_INTERVAL.get(interval),
                "followUpDate": _day_text(f.get("followUpDate")),
                "adoptionStatus": adoption,
                "adoptionLabel": enum_label("ADOPTION_STATUS", adoption) if adoption else "",
                "unitsProduced": f.get("unitsProduced"),
                "unitsSold": f.get("unitsSold"),
                "revenue": money_text(f.get("revenue")),
                "ordersReceived": f.get("ordersReceived"),
            }
        )
    prototypes = [
        {"stageEntryId": p["_entryId"], "code": str(p.get("prototypeCode") or ""), "name": str(p.get("name") or "")}
        for p in collections.get("prototype", [])
        if p.get("_entryId")
    ]
    artisans: dict[str, dict[str, Any]] = {}
    for person in collections.get("participant", []):
        name = str(person.get("name") or "").strip()
        if not name:
            continue
        ref = str(person.get("artisanRef") or "").strip() or None
        artisans.setdefault(ref or f"name:{name.casefold()}", {"artisanId": ref, "artisanName": name})
    return {"fromReport": from_report, "prototypeOptions": prototypes, "artisanOptions": list(artisans.values())}


async def _stage_collections(workshop_id: str) -> dict[str, list[dict[str, Any]]]:
    rows = await db.dwstageentry.find_many(
        where={"designWorkshopId": workshop_id, "deletedAt": None, "entityKey": {"in": list(STAGE_ENTITIES)}},
        order=[{"ordinal": "asc"}, {"createdAt": "asc"}, {"id": "asc"}],
    )
    return group_rows(rows)[1]


def _checkpoint_order(row: Any) -> int:
    return CHECKPOINT_MONTHS.get(_enum_text(row.checkpoint), 99)


async def outcomes_payload(workshop_id: str, user: Any) -> dict[str, Any]:
    access = await outcome_access(workshop_id, user)
    closes_on = await ensure_for_workshop(access.record)
    follow_ups = await db.dwoutcomefollowup.find_many(
        where={"designWorkshopId": workshop_id}, include=FOLLOW_UP_INCLUDE
    )
    report = stage_report(await _stage_collections(workshop_id))
    return {
        "workshopId": workshop_id,
        "workshopTitle": access.record.title,
        "closesOn": closes_on.isoformat() if closes_on else None,
        "followUps": [follow_up_out(row) for row in sorted(follow_ups, key=_checkpoint_order)],
        **report,
        "canRecord": access.can_record,
        "readOnlyReason": access.refusal,
    }


async def _follow_up_or_404(workshop_id: str, checkpoint: str) -> Any:
    row = await db.dwoutcomefollowup.find_unique(
        where={"designWorkshopId_checkpoint": {"designWorkshopId": workshop_id, "checkpoint": checkpoint}}
    )
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NO_FOLLOW_UPS)
    return row


async def _checked_prototypes(workshop_id: str, body: OutcomeFollowUpSave) -> list[dict[str, Any]]:
    wanted = {p.stageEntryId.strip() for p in body.prototypes if p.stageEntryId and p.stageEntryId.strip()}
    if wanted:
        known = await db.dwstageentry.find_many(
            where={"id": {"in": sorted(wanted)}, "designWorkshopId": workshop_id, "entityKey": "prototype", "deletedAt": None}
        )
        if {row.id for row in known} != wanted:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=UNKNOWN_PROTOTYPE)
    return [
        {
            "stageEntryId": (p.stageEntryId or "").strip() or None,
            "name": p.name.strip(),
            "adopted": p.adopted,
            "unitsMade": p.unitsMade,
        }
        for p in body.prototypes
    ]


async def _checked_incomes(body: OutcomeFollowUpSave) -> list[dict[str, Any]]:
    wanted = {i.artisanId.strip() for i in body.incomes if i.artisanId and i.artisanId.strip()}
    if wanted:
        known = await db.artisan.find_many(where={"id": {"in": sorted(wanted)}})
        if {row.id for row in known} != wanted:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=UNKNOWN_ARTISAN)
    return [
        {
            "artisanId": (i.artisanId or "").strip() or None,
            "artisanName": i.artisanName.strip(),
            "monthlyIncomeBefore": i.monthlyIncomeBefore,
            "monthlyIncomeNow": i.monthlyIncomeNow,
            "note": (i.note or "").strip() or None,
        }
        for i in body.incomes
    ]


def _events(body: OutcomeFollowUpSave) -> list[dict[str, Any]]:
    return [
        {
            "kind": e.kind,
            "name": e.name.strip(),
            "place": (e.place or "").strip() or None,
            "startsOn": stored_day(e.startsOn) if e.startsOn else None,
            "endsOn": stored_day(e.endsOn) if e.endsOn else None,
            "ordersCount": e.ordersCount,
            "salesValue": e.salesValue,
        }
        for e in body.events
    ]


async def save_follow_up(workshop_id: str, checkpoint: str, body: OutcomeFollowUpSave, user: Any) -> dict[str, Any]:
    access = await access_to_record(workshop_id, user)
    await ensure_for_workshop(access.record)
    follow_up = await _follow_up_or_404(workshop_id, checkpoint)
    prototypes = await _checked_prototypes(workshop_id, body)
    incomes = await _checked_incomes(body)
    events = _events(body)
    columns = {
        "status": body.status,
        "prototypeAdopted": body.prototypeAdopted,
        "unitsMade": body.unitsMade,
        "ordersCount": body.ordersCount,
        "ordersValue": body.ordersValue,
        "notes": (body.notes or "").strip() or None,
        "recordedById": user.id,
        "recordedAt": datetime.now(UTC),
        "version": {"increment": 1},
    }
    async with db.tx() as tx:
        written = await tx.dwoutcomefollowup.update_many(
            where={"id": follow_up.id, "version": body.version}, data=columns
        )
        if not written:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=STALE)
        for delegate in (tx.dwoutcomeprototype, tx.dwoutcomeevent, tx.dwoutcomeincome):
            await delegate.delete_many(where={"followUpId": follow_up.id})
        if prototypes:
            await tx.dwoutcomeprototype.create_many(data=[{**p, "followUpId": follow_up.id} for p in prototypes])
        if events:
            await tx.dwoutcomeevent.create_many(data=[{**e, "followUpId": follow_up.id} for e in events])
        if incomes:
            await tx.dwoutcomeincome.create_many(data=[{**i, "followUpId": follow_up.id} for i in incomes])
    saved = await db.dwoutcomefollowup.find_unique(where={"id": follow_up.id}, include=FOLLOW_UP_INCLUDE)
    return follow_up_out(saved)


def _photo_refusal(media: Any, user_id: str, workshop_id: str, follow_up_id: str) -> tuple[int, str] | None:
    if media is None or media.uploadedById != user_id or getattr(media, "removedAt", None) is not None:
        return status.HTTP_404_NOT_FOUND, PHOTO_NOT_FOUND
    if _enum_text(media.mediaType) != "IMAGE":
        return status.HTTP_422_UNPROCESSABLE_CONTENT, PHOTO_ONLY
    linked_type = media.linkedRecordType or MEDIA_LINK
    linked_id = media.linkedRecordId or follow_up_id
    filed_under = media.designWorkshopId or workshop_id
    if linked_type != MEDIA_LINK or linked_id != follow_up_id or filed_under != workshop_id:
        return status.HTTP_409_CONFLICT, PHOTO_FILED_ELSEWHERE
    return None


async def file_photos(workshop_id: str, checkpoint: str, media_ids: list[str], user: Any) -> dict[str, Any]:
    await access_to_record(workshop_id, user)
    follow_up = await _follow_up_or_404(workshop_id, checkpoint)
    wanted = sorted({m.strip() for m in media_ids if m.strip()})
    found = {row.id: row for row in await db.mediafile.find_many(where={"id": {"in": wanted}})}
    for media_id in wanted:
        refusal = _photo_refusal(found.get(media_id), user.id, workshop_id, follow_up.id)
        if refusal is not None:
            raise HTTPException(status_code=refusal[0], detail=refusal[1])
    filed = await db.mediafile.update_many(
        where={"id": {"in": wanted}},
        data={"designWorkshopId": workshop_id, "linkedRecordType": MEDIA_LINK, "linkedRecordId": follow_up.id},
    )
    return {"followUpId": follow_up.id, "filed": filed}
