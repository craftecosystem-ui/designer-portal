from __future__ import annotations

import asyncio

from app.services import mailer, weekly_digest


def _payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "digestId": "dg_1",
        "recipientName": "Meera",
        "weekStart": "2026-10-19",
        "waiting": 4,
        "overdue": 2,
        "newThisWeek": 11,
        "sections": [
            {
                "key": "waiting",
                "label": "Waiting for you",
                "total": 4,
                "lines": [
                    {
                        "key": "approvals",
                        "label": "Reports to approve",
                        "count": 4,
                        "link": "/design-workshop-approvals",
                    }
                ],
                "items": [
                    {
                        "title": "Kantha, Bolpur",
                        "link": "/design-workshop-approvals/ws_1",
                        "since": "2026-10-09",
                    },
                    {
                        "title": "Dhokra, Bastar",
                        "link": "/design-workshop-approvals/ws_2",
                        "since": None,
                    },
                    {
                        "title": "Ikat, Pochampally",
                        "link": "/design-workshop-approvals/ws_3",
                        "since": None,
                    },
                    {
                        "title": "Bidri, Bidar",
                        "link": "/design-workshop-approvals/ws_4",
                        "since": None,
                    },
                ],
            },
            {"key": "overdue", "label": "Overdue", "total": 2, "lines": [], "items": []},
            {"key": "new", "label": "New this week", "total": 11, "lines": []},
        ],
        "coverage": {
            "label": "Reports in",
            "value": 41,
            "of": 58,
            "percent": 71,
            "scope": "Every workshop",
        },
    }
    payload.update(overrides)
    return payload


def test_the_kill_switch_beats_force() -> None:
    from app.core.config import get_settings

    off = get_settings().model_copy(update={"weekly_digest_enabled": False})
    answer = asyncio.run(weekly_digest.run_weekly_digests(force=True, settings=off))
    assert answer == {"ran": False, "reason": "disabled"}


def test_every_title_is_escaped() -> None:
    hostile = _payload()
    hostile["sections"][0]["items"][0]["title"] = "<script>alert(1)</script>"  # type: ignore[index]
    rendered = mailer.render(mailer.WEEKLY_DIGEST, hostile)
    assert "<script>" not in rendered.html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in rendered.html
