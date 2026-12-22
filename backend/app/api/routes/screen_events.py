from datetime import UTC, datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import Field

from app.core.deps import get_signed_in_user_or_none, require_usage_reader
from app.schemas.common import APIModel
from app.services import screen_events, screen_reports, usage

router = APIRouter(prefix="/usage/screen-events", tags=["usage"])


class ScreenEventBody(APIModel):
    id: str = Field(min_length=1, max_length=64)
    screen: str = Field(min_length=1, max_length=96)
    action: str = Field(min_length=1, max_length=32)
    at: datetime
    durationMs: int | None = None


class ScreenEventBatchBody(APIModel):
    client: Literal["web", "android"]
    appVersion: str | None = Field(default=None, max_length=64)
    events: list[ScreenEventBody] = Field(max_length=screen_events.MAX_EVENTS_PER_BATCH)


_WITHHELD_NOTE = (
    "Any figure with fewer than {floor} people behind it is hidden, so that no one can be singled "
    "out. A hidden figure is shown as a dash, never as a zero."
)

_TIME_NOTE = (
    "Time on screen counts only while the screen was in front of the person: it stops when the app "
    "or the tab goes to the background, and a single visit counts at most four hours."
)

_SPLIT_NOTE = (
    "Do not add the people counts across web and Android: someone who uses both is counted in each."
)


def _utc(moment: datetime) -> datetime:
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=UTC)


def _bad_request(exc: Exception) -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post("")
async def record_screen_events(
    payload: ScreenEventBatchBody,
    user: Any | None = Depends(get_signed_in_user_or_none),
) -> dict[str, Any]:
    events = [
        screen_events.ScreenEventIn(
            id=event.id.strip().lower(),
            screen=event.screen.strip(),
            action=event.action.strip(),
            at=event.at,
            duration_ms=event.durationMs,
        )
        for event in payload.events
    ]
    try:
        outcome = await screen_events.record_batch(
            user=user,
            client=payload.client,
            app_version=payload.appVersion,
            events=events,
        )
    except screen_events.ScreenEventRefusal as exc:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE, detail=str(exc)
        ) from exc
    return {
        "recorded": outcome.recorded,
        "accepted": outcome.accepted,
        "duplicates": outcome.duplicates,
        "refused": outcome.refused,
        "appVersionKept": outcome.app_version_kept,
        "reason": outcome.reason,
    }


@router.get("/screens")
async def screen_visits(
    raw_from: datetime = Query(..., alias="from"),
    raw_to: datetime = Query(..., alias="to"),
    _: Any = Depends(require_usage_reader),
) -> dict[str, Any]:
    try:
        report = await screen_reports.screen_visits(_utc(raw_from), _utc(raw_to))
    except usage.UsageRuleViolation as exc:
        raise _bad_request(exc) from exc
    return {
        **report,
        "notes": [
            _WITHHELD_NOTE.format(floor=usage.MIN_IDENTIFIED_USERS_FOR_ROUTE),
            "A view is one visit to a screen. Coming back to it from another app is the same visit.",
            _TIME_NOTE,
            _SPLIT_NOTE,
            "Every registered screen is listed, including the ones nobody opened in this period.",
        ],
    }


@router.get("/actions")
async def screen_actions(
    raw_from: datetime = Query(..., alias="from"),
    raw_to: datetime = Query(..., alias="to"),
    screen: list[str] | None = Query(None),
    _: Any = Depends(require_usage_reader),
) -> dict[str, Any]:
    try:
        report = await screen_reports.screen_actions(
            _utc(raw_from), _utc(raw_to), screens=screen
        )
    except usage.UsageRuleViolation as exc:
        raise _bad_request(exc) from exc
    return {
        **report,
        "notes": [
            _WITHHELD_NOTE.format(floor=usage.MIN_IDENTIFIED_USERS_FOR_ROUTE),
            "An action is counted when the person presses it, whether or not it then succeeded.",
            "The totals per action leave out hidden rows.",
            _SPLIT_NOTE,
        ],
    }


@router.get("/timeline")
async def screen_timeline(
    raw_from: datetime = Query(..., alias="from"),
    raw_to: datetime = Query(..., alias="to"),
    bucket: str = Query("day"),
    screen: list[str] | None = Query(None),
    _: Any = Depends(require_usage_reader),
) -> dict[str, Any]:
    try:
        report = await screen_reports.screen_timeline(
            _utc(raw_from), _utc(raw_to), bucket=bucket, screens=screen
        )
    except usage.UsageRuleViolation as exc:
        raise _bad_request(exc) from exc
    return {
        **report,
        "notes": [
            _WITHHELD_NOTE.format(floor=usage.MIN_IDENTIFIED_USERS_FOR_ROUTE),
            "Days and hours are in UTC and are labelled by when they start. Events are placed by "
            "when they happened on the device, so work done offline lands on the right day.",
            _TIME_NOTE,
        ],
    }
