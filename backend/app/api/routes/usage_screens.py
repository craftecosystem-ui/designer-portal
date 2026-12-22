from datetime import UTC, datetime, timedelta
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import Field

from app.core import deps
from app.core.deps import get_current_user, require_usage_reader
from app.scale.rate_limit import _TokenBuckets, client_address
from app.schemas.common import APIModel
from app.services import screen_usage, screen_usage_reports, usage

router = APIRouter(prefix="/usage", tags=["usage"])

BATCHES_PER_MINUTE = 30

DEFAULT_WINDOW = timedelta(days=30)

_batches = _TokenBuckets(capacity=BATCHES_PER_MINUTE, refill_per_second=BATCHES_PER_MINUTE / 60.0)


class ScreenEventBody(APIModel):
    id: str | None = Field(default=None, max_length=64)
    screen: str = Field(min_length=1, max_length=96)
    kind: Literal["VIEW", "ACTION"]
    action: str | None = Field(default=None, max_length=32)
    durationMs: int | None = None
    at: datetime


class ScreenEventBatchBody(APIModel):
    clientApp: Literal["web", "android"]
    appVersion: str | None = Field(default=None, max_length=64)
    events: list[ScreenEventBody] = Field(max_length=screen_usage.MAX_EVENTS_PER_BATCH)


async def signed_in_or_none(
    credentials: HTTPAuthorizationCredentials | None = Depends(deps.bearer_scheme),
) -> Any | None:
    if credentials is None:
        return None
    return await deps._user_from_bearer(credentials, allowed_scopes=frozenset())


def _bad_request(exc: Exception) -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


def _window(raw_from: datetime | None, raw_to: datetime | None) -> tuple[datetime, datetime]:
    until = raw_to if raw_to is not None else datetime.now(UTC)
    until = until if until.tzinfo is not None else until.replace(tzinfo=UTC)
    since = raw_from if raw_from is not None else until - DEFAULT_WINDOW
    since = since if since.tzinfo is not None else since.replace(tzinfo=UTC)
    return since, until


@router.post("/app-screens/events")
async def record_app_screen_events(
    request: Request,
    payload: ScreenEventBatchBody,
    user: Any | None = Depends(signed_in_or_none),
) -> dict[str, Any]:
    sent = usage.normalise_client_app(request.headers.get(usage.CLIENT_APP_HEADER))
    if sent != payload.clientApp:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"clientApp says {payload.clientApp} but the X-Client-App header says {sent}.",
        )
    identity = f"user:{user.id}" if user is not None else client_address(request.scope)
    allowed, wait = _batches.take(identity)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many screen-event batches. Send them together, less often.",
            headers={"Retry-After": str(max(1, round(wait)))},
        )
    events = [
        screen_usage.ScreenEventIn(
            screen=event.screen.strip(),
            kind=event.kind,
            at=event.at,
            action=event.action.strip() if event.action is not None else None,
            duration_ms=event.durationMs,
            id=event.id.strip().lower() if event.id else None,
        )
        for event in payload.events
    ]
    try:
        outcome = await screen_usage.record_batch(
            user=user, client=payload.clientApp, app_version=payload.appVersion, events=events
        )
    except screen_usage.ScreenEventRefusal as exc:
        raise _bad_request(exc) from exc
    return {"accepted": outcome.accepted, "rejected": outcome.rejected, "recorded": outcome.recorded}


@router.get("/app-screens")
async def app_screens(
    raw_from: datetime | None = Query(default=None, alias="from"),
    raw_to: datetime | None = Query(default=None, alias="to"),
    client_app: str = Query(default="all", alias="clientApp"),
    cursor: str | None = Query(default=None),
    _: Any = Depends(require_usage_reader),
) -> dict[str, Any]:
    since, until = _window(raw_from, raw_to)
    try:
        return await screen_usage_reports.screens_report(
            since,
            until,
            client=screen_usage_reports.checked_client(client_app),
            cursor=screen_usage_reports.checked_cursor(cursor),
        )
    except usage.UsageRuleViolation as exc:
        raise _bad_request(exc) from exc


@router.get("/app-screens/timeline")
async def app_screens_timeline(
    raw_from: datetime | None = Query(default=None, alias="from"),
    raw_to: datetime | None = Query(default=None, alias="to"),
    bucket: str = Query(default="day"),
    client_app: str = Query(default="all", alias="clientApp"),
    screen: str | None = Query(default=None),
    _: Any = Depends(require_usage_reader),
) -> dict[str, Any]:
    since, until = _window(raw_from, raw_to)
    try:
        return await screen_usage_reports.timeline_report(
            since,
            until,
            bucket=bucket,
            client=screen_usage_reports.checked_client(client_app),
            screen=screen_usage_reports.checked_screen(screen),
        )
    except usage.UsageRuleViolation as exc:
        raise _bad_request(exc) from exc


@router.get("/app-actions")
async def app_actions(
    raw_from: datetime | None = Query(default=None, alias="from"),
    raw_to: datetime | None = Query(default=None, alias="to"),
    client_app: str = Query(default="all", alias="clientApp"),
    _: Any = Depends(require_usage_reader),
) -> dict[str, Any]:
    since, until = _window(raw_from, raw_to)
    try:
        return await screen_usage_reports.actions_report(
            since, until, client=screen_usage_reports.checked_client(client_app)
        )
    except usage.UsageRuleViolation as exc:
        raise _bad_request(exc) from exc


@router.get("/me/app-screens")
async def my_app_screens(
    raw_from: datetime | None = Query(default=None, alias="from"),
    raw_to: datetime | None = Query(default=None, alias="to"),
    current_user: Any = Depends(get_current_user),
) -> dict[str, Any]:
    since, until = _window(raw_from, raw_to)
    try:
        return await screen_usage_reports.my_screens(str(current_user.id), since, until)
    except usage.UsageRuleViolation as exc:
        raise _bad_request(exc) from exc
