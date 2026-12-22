from __future__ import annotations

from typing import Any

from app.core.config import get_settings
from app.core.db import db
from app.core.deps import get_value
from app.services import cross_portal
from app.services.cross_portal_client import PeerUnavailable, peer_call
from app.transcription import ledger

ACTION_UNLINK = "UNLINK"
OUTCOME_REFUSED = "REFUSED"


async def log_access(
    user: Any,
    action: str,
    outcome: str,
    *,
    artisan_id: str | None = None,
    remote_artisan_id: str | None = None,
    matched_by: str | None = None,
) -> None:
    await db.crossportalaccesslog.create(
        data={
            "userId": get_value(user, "id"),
            "action": action,
            "outcome": outcome,
            "artisanId": artisan_id,
            "remoteArtisanId": remote_artisan_id,
            "matchedBy": matched_by,
        }
    )


async def sharing_refused(artisan_id: str) -> bool:
    current = await ledger.current_states(
        db, ledger.ARTISAN, [artisan_id], purpose=ledger.CROSS_PORTAL_SHARING
    )
    return (current.get(artisan_id) or {}).get("state") == ledger.REFUSED


async def unlink(artisan_id: str, *, user: Any, action: str, outcome: str) -> bool:
    link = await db.crossportalartisanlink.find_unique(where={"artisanId": artisan_id})
    if link is None:
        return False
    settings = get_settings()
    if cross_portal.active(settings, needs_url=True):
        try:
            await peer_call(
                settings,
                "DELETE",
                f"/artisans/{link.remoteArtisanId}/links/{artisan_id}",
                requested_by=get_value(user, "id"),
            )
        except PeerUnavailable:
            pass
    await db.crossportalartisanlink.delete_many(where={"artisanId": artisan_id})
    await log_access(user, action, outcome, artisan_id=artisan_id, remote_artisan_id=link.remoteArtisanId)
    return True


async def after_sharing_refused(artisan_id: str, user: Any) -> None:
    await unlink(artisan_id, user=user, action=ACTION_UNLINK, outcome=OUTCOME_REFUSED)
