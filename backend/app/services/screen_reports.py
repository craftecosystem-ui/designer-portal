from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import Any

from app.core.db import db
from app.services import usage
from app.services.screen_registry import (
    DWELL_ACTIONS,
    SCREEN_CLIENTS,
    RegisteredScreen,
    screen_registry,
)

VISIT_METRICS: tuple[str, ...] = (
    "views",
    "timeMs",
    "avgViewMs",
    "medianViewMs",
    "actions",
    "identifiedUsers",
)

ACTION_METRICS: tuple[str, ...] = ("events", "identifiedUsers")

_DWELL = sorted(DWELL_ACTIONS)


def checked_screens(names: Sequence[str] | None) -> list[RegisteredScreen]:
    registry = screen_registry()
    if not names:
        return list(registry.screens)
    wanted: list[RegisteredScreen] = []
    for name in sorted({value.strip() for value in names if value and value.strip()}):
        screen = registry.find(name)
        if screen is None:
            raise usage.UsageRuleViolation(f"{name!r} is not a registered screen.")
        wanted.append(screen)
    if not wanted:
        raise usage.UsageRuleViolation("'screen' was given but every value was blank.")
    return wanted


def _guarded(entry: dict[str, Any], keys: Sequence[str], what: str) -> dict[str, Any]:
    people = int(entry.get("identifiedUsers") or 0)
    if 0 < people < usage.MIN_IDENTIFIED_USERS_FOR_ROUTE:
        return usage.withhold(entry, keys, what=what)
    return {**entry, "withheld": False}


def _visit_entry(row: dict[str, Any] | None) -> dict[str, Any]:
    if row is None:
        return {
            "views": 0,
            "timeMs": 0,
            "avgViewMs": None,
            "medianViewMs": None,
            "actions": 0,
            "identifiedUsers": 0,
        }
    views = int(row["views"] or 0)
    dwell = int(row["dwell_ms"] or 0)
    return {
        "views": views,
        "timeMs": dwell,
        "avgViewMs": round(dwell / views) if views else None,
        "medianViewMs": usage.round_ms(row["median_view_ms"]),
        "actions": int(row["actions"] or 0),
        "identifiedUsers": int(row["identified_users"] or 0),
    }


def _split(rows: Sequence[Any], key: str) -> tuple[dict[Any, Any], dict[tuple[Any, str], Any]]:
    whole: dict[Any, Any] = {}
    per_client: dict[tuple[Any, str], Any] = {}
    for row in rows:
        if int(row["all_clients"] or 0):
            whole[row[key]] = row
        else:
            per_client[(row[key], str(row["client"]))] = row
    return whole, per_client


async def screen_visits(since: datetime, until: datetime) -> dict[str, Any]:
    since, until = usage.ensure_window(since, until)
    screens = list(screen_registry().screens)
    start, end = usage.sql_window(since, until)
    rows = await db.query_raw(
        """
        SELECT
          screen                                                                    AS screen,
          "clientApp"                                                               AS client,
          GROUPING("clientApp")::int                                                AS all_clients,
          COUNT(*) FILTER (WHERE action = 'view')::int                              AS views,
          COALESCE(SUM("durationMs") FILTER (WHERE action = ANY($4::text[])), 0)::bigint AS dwell_ms,
          percentile_cont(0.5) WITHIN GROUP (ORDER BY "durationMs")
            FILTER (WHERE action = 'view')                                          AS median_view_ms,
          COUNT(*) FILTER (WHERE NOT (action = ANY($4::text[])))::int               AS actions,
          COUNT(DISTINCT "userId")::int                                             AS identified_users
        FROM "ScreenEvent"
        WHERE screen = ANY($1::text[])
          AND "occurredAt" >= $2::timestamp
          AND "occurredAt" <  $3::timestamp
        GROUP BY GROUPING SETS ((screen, "clientApp"), (screen))
        """,
        [screen.name for screen in screens],
        start,
        end,
        _DWELL,
    )
    whole, per_client = _split(rows, "screen")

    out: list[dict[str, Any]] = []
    for screen in screens:
        entry = _guarded(
            {
                "screen": screen.name,
                "label": screen.label,
                "clients": screen.clients(),
                **_visit_entry(whole.get(screen.name)),
            },
            VISIT_METRICS,
            "this screen in this period",
        )
        entry["byClient"] = {
            client: _guarded(
                _visit_entry(per_client.get((screen.name, client))),
                VISIT_METRICS,
                f"this screen on {client} in this period",
            )
            for client in SCREEN_CLIENTS
        }
        out.append(entry)
    out.sort(key=lambda row: (-(row["views"] or 0), row["screen"]))

    return {
        "from": since,
        "to": until,
        "minimumIdentifiedUsers": usage.MIN_IDENTIFIED_USERS_FOR_ROUTE,
        "screens": out,
        "totals": _visit_totals(out),
    }


def _visit_totals(screens: Sequence[dict[str, Any]]) -> dict[str, Any]:
    shown = [row for row in screens if not row["withheld"]]
    totals: dict[str, Any] = {
        "screensRegistered": len(screens),
        "screensWithheld": len(screens) - len(shown),
        "screensOpened": sum(1 for row in shown if row["views"]),
        "byClient": {},
    }
    for client in SCREEN_CLIENTS:
        parts = [row["byClient"][client] for row in screens if not row["byClient"][client]["withheld"]]
        totals["byClient"][client] = {
            "views": sum(int(part["views"] or 0) for part in parts),
            "timeMs": sum(int(part["timeMs"] or 0) for part in parts),
            "actions": sum(int(part["actions"] or 0) for part in parts),
        }
    return totals


def _action_entry(row: dict[str, Any] | None) -> dict[str, Any]:
    if row is None:
        return {"events": 0, "identifiedUsers": 0}
    return {"events": int(row["events"] or 0), "identifiedUsers": int(row["identified_users"] or 0)}


async def screen_actions(
    since: datetime, until: datetime, *, screens: Sequence[str] | None = None
) -> dict[str, Any]:
    since, until = usage.ensure_window(since, until)
    wanted = checked_screens(screens)
    by_name = {screen.name: screen for screen in wanted}
    actions = screen_registry().recorded_actions()
    start, end = usage.sql_window(since, until)
    rows = await db.query_raw(
        """
        SELECT
          screen || ' ' || action             AS pair,
          "clientApp"                         AS client,
          GROUPING("clientApp")::int          AS all_clients,
          COUNT(*)::int                       AS events,
          COUNT(DISTINCT "userId")::int       AS identified_users
        FROM "ScreenEvent"
        WHERE screen = ANY($1::text[])
          AND action = ANY($4::text[])
          AND "occurredAt" >= $2::timestamp
          AND "occurredAt" <  $3::timestamp
        GROUP BY GROUPING SETS ((screen, action, "clientApp"), (screen, action))
        """,
        list(by_name),
        start,
        end,
        actions,
    )
    whole, per_client = _split(rows, "pair")

    out: list[dict[str, Any]] = []
    for pair, row in whole.items():
        name, action = str(pair).split(" ", 1)
        entry = _guarded(
            {
                "screen": name,
                "label": by_name[name].label,
                "action": action,
                **_action_entry(row),
            },
            ACTION_METRICS,
            "this action on this screen in this period",
        )
        entry["byClient"] = {
            client: _guarded(
                _action_entry(per_client.get((pair, client))),
                ACTION_METRICS,
                f"this action on {client} in this period",
            )
            for client in SCREEN_CLIENTS
        }
        out.append(entry)
    out.sort(key=lambda row: (-(row["events"] or 0), row["screen"], row["action"]))

    return {
        "from": since,
        "to": until,
        "actions": actions,
        "screens": [screen.name for screen in wanted],
        "minimumIdentifiedUsers": usage.MIN_IDENTIFIED_USERS_FOR_ROUTE,
        "rows": out,
        "totals": _action_totals(out, actions),
    }


def _action_totals(rows: Sequence[dict[str, Any]], actions: Sequence[str]) -> list[dict[str, Any]]:
    totals: list[dict[str, Any]] = []
    for action in actions:
        entry: dict[str, Any] = {"action": action, "events": 0}
        for client in SCREEN_CLIENTS:
            entry[client] = 0
        for row in rows:
            if row["action"] != action or row["withheld"]:
                continue
            entry["events"] += int(row["events"] or 0)
            for client in SCREEN_CLIENTS:
                part = row["byClient"][client]
                entry[client] += 0 if part["withheld"] else int(part["events"] or 0)
        totals.append(entry)
    return totals


async def screen_timeline(
    since: datetime,
    until: datetime,
    *,
    bucket: str = "day",
    screens: Sequence[str] | None = None,
) -> dict[str, Any]:
    since, until = usage.ensure_window(since, until)
    wanted = checked_screens(screens)
    unit = str(bucket or "").strip().lower()
    if unit not in usage.TIMELINE_BUCKETS:
        raise usage.UsageRuleViolation(
            f"A timeline is bucketed by one of {', '.join(usage.TIMELINE_BUCKETS)}; {bucket!r} is "
            f"neither."
        )
    expected = usage.expected_buckets(since, until, unit)
    if expected > usage.MAX_TIMELINE_BUCKETS:
        raise usage.UsageRuleViolation(
            f"That period would need {expected} points at one per {unit}, and a chart can show at "
            f"most {usage.MAX_TIMELINE_BUCKETS}. Choose a shorter period, or one point per day."
        )
    start, end = usage.sql_window(since, until)
    rows = await db.query_raw(
        """
        WITH scoped AS (
          SELECT date_trunc($1::text, "occurredAt") AS at_bucket, "clientApp", action,
                 "durationMs", "userId"
          FROM "ScreenEvent"
          WHERE screen = ANY($2::text[])
            AND "occurredAt" >= $3::timestamp
            AND "occurredAt" <  $4::timestamp
        )
        SELECT
          to_char(at_bucket, 'YYYY-MM-DD"T"HH24:MI:SS"Z"')                          AS bucket,
          "clientApp"                                                               AS client,
          GROUPING("clientApp")::int                                                AS all_clients,
          COUNT(*) FILTER (WHERE action = 'view')::int                              AS views,
          COALESCE(SUM("durationMs") FILTER (WHERE action = ANY($5::text[])), 0)::bigint AS dwell_ms,
          NULL::float8                                                              AS median_view_ms,
          COUNT(*) FILTER (WHERE NOT (action = ANY($5::text[])))::int               AS actions,
          COUNT(DISTINCT "userId")::int                                             AS identified_users
        FROM scoped
        GROUP BY GROUPING SETS ((at_bucket, "clientApp"), (at_bucket))
        """,
        unit,
        [screen.name for screen in wanted],
        start,
        end,
        _DWELL,
    )
    whole, per_client = _split(rows, "bucket")

    metrics = ("views", "timeMs", "avgViewMs", "actions", "identifiedUsers")
    series: list[dict[str, Any]] = []
    for label in usage.bucket_labels(since, until, unit):
        entry = _guarded(
            {"bucket": label, **_trimmed(_visit_entry(whole.get(label)))},
            metrics,
            f"this {unit}",
        )
        entry["byClient"] = {
            client: _guarded(
                _trimmed(_visit_entry(per_client.get((label, client)))),
                metrics,
                f"this {unit} on {client}",
            )
            for client in SCREEN_CLIENTS
        }
        series.append(entry)

    return {
        "from": since,
        "to": until,
        "bucket": unit,
        "screens": [screen.name for screen in wanted],
        "minimumIdentifiedUsers": usage.MIN_IDENTIFIED_USERS_FOR_ROUTE,
        "maxBuckets": usage.MAX_TIMELINE_BUCKETS,
        "series": series,
    }


def _trimmed(entry: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in entry.items() if key != "medianViewMs"}
