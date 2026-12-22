from __future__ import annotations

import json
import re
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from types import MappingProxyType
from typing import Any, Literal

from app.core.db import db
from app.services import usage

REGISTRY_FILE = Path(__file__).resolve().parents[1] / "data" / "screen_registry.json"

SCREEN_CLIENTS: tuple[str, ...] = ("web", "android")

VIEW_ACTION = "view"

MAX_EVENTS_PER_BATCH = 200

MAX_SIGNED_OUT_EVENTS = 20

MAX_VIEW_MS = 30 * 60 * 1000

MAX_EVENT_AGE = timedelta(days=7)

MAX_CLOCK_AHEAD = timedelta(minutes=15)

EVENT_ID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")

APP_VERSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]{0,39}$")

EventKind = Literal["VIEW", "ACTION"]


@dataclass(frozen=True, slots=True)
class ScreenRegistry:
    actions: tuple[str, ...]
    public: MappingProxyType[str, bool]

    def names(self) -> list[str]:
        return list(self.public)

    def knows(self, name: str) -> bool:
        return name in self.public


@lru_cache(maxsize=1)
def screen_registry() -> ScreenRegistry:
    data = json.loads(REGISTRY_FILE.read_text(encoding="utf-8"))
    return ScreenRegistry(
        actions=tuple(data["actions"]),
        public=MappingProxyType({row["name"]: bool(row["public"]) for row in data["screens"]}),
    )


@dataclass(frozen=True, slots=True)
class ScreenEventIn:
    screen: str
    kind: EventKind
    at: datetime
    action: str | None = None
    duration_ms: int | None = None
    id: str | None = None


@dataclass(frozen=True, slots=True)
class BatchOutcome:
    recorded: bool
    accepted: int
    rejected: int


class ScreenEventRefusal(ValueError):
    pass


def checked_app_version(raw: str | None) -> str | None:
    value = (raw or "").strip()
    return value if APP_VERSION_RE.match(value) else None


def is_valid(event: ScreenEventIn, *, registry: ScreenRegistry, signed_in: bool, now: datetime) -> bool:
    if event.id is not None and not EVENT_ID_RE.match(event.id):
        return False
    if not registry.knows(event.screen):
        return False
    if not signed_in and not registry.public[event.screen]:
        return False
    if event.at.tzinfo is None or event.at > now + MAX_CLOCK_AHEAD or event.at < now - MAX_EVENT_AGE:
        return False
    if event.kind == "VIEW":
        return event.action is None and event.duration_ms is not None and event.duration_ms >= 0
    return event.action in registry.actions and event.duration_ms is None


def _row(
    event: ScreenEventIn,
    *,
    plan: usage.CollectionPlan,
    user_id: str | None,
    client: str,
    app_version: str | None,
) -> dict[str, Any]:
    is_view = event.kind == "VIEW"
    return {
        "id": event.id or str(uuid.uuid4()),
        "userId": user_id if plan.attribute else None,
        "screen": event.screen,
        "action": VIEW_ACTION if is_view else event.action,
        "clientApp": client,
        "appVersion": app_version,
        "durationMs": min(int(event.duration_ms or 0), MAX_VIEW_MS) if is_view else None,
        "consentState": plan.consent_state,
        "consentBasis": plan.consent_basis,
        "occurredAt": event.at.astimezone(UTC),
    }


async def record_batch(
    *,
    user: Any | None,
    client: str,
    app_version: str | None,
    events: Sequence[ScreenEventIn],
    now: datetime | None = None,
) -> BatchOutcome:
    if client not in SCREEN_CLIENTS:
        raise ScreenEventRefusal(f"Screen events come from {' or '.join(SCREEN_CLIENTS)}, not {client!r}.")
    if user is None and len(events) > MAX_SIGNED_OUT_EVENTS:
        raise ScreenEventRefusal(
            f"Without a session a batch may carry at most {MAX_SIGNED_OUT_EVENTS} screen events; "
            f"this one carried {len(events)}."
        )
    plan = usage.plan_for_user(user)
    if not plan.record:
        return BatchOutcome(recorded=False, accepted=0, rejected=0)

    registry = screen_registry()
    moment = now if now is not None else datetime.now(UTC)
    version = checked_app_version(app_version)
    user_id = str(getattr(user, "id", "") or "") or None
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    rejected = 0
    for event in events:
        if not is_valid(event, registry=registry, signed_in=user is not None, now=moment) or (
            event.id is not None and event.id in seen
        ):
            rejected += 1
            continue
        if event.id is not None:
            seen.add(event.id)
        rows.append(_row(event, plan=plan, user_id=user_id, client=client, app_version=version))

    if rows:
        await db.screenevent.create_many(data=rows, skip_duplicates=True)
    return BatchOutcome(recorded=True, accepted=len(rows), rejected=rejected)


async def forget_person(user_id: str) -> int:
    return int(await db.screenevent.delete_many(where={"userId": user_id}))


usage.register_withdrawal_hook(forget_person)
