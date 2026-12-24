from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

from app.services.datareport import share_links, share_snapshot

NOW = datetime(2026, 11, 5, 10, 0, tzinfo=UTC)


def _media(mid: str, kind: str, size: int = 10, day: datetime | None = None, **extra: object) -> SimpleNamespace:
    return SimpleNamespace(
        id=mid,
        mediaType=kind,
        sizeBytes=size,
        recordedAt=day or NOW,
        createdAt=day or NOW,
        transcriptStatus=extra.pop("transcriptStatus", None),
        transcriptText=extra.pop("transcriptText", None),
        **extra,
    )


def test_tokens_are_stable_unguessable_and_shaped():
    one = share_links.token_for("abc", "secret-one")
    assert one == share_links.token_for("abc", "secret-one")
    assert len(one) == share_links.TOKEN_LENGTH
    assert share_links.well_formed(one)
    assert one != share_links.token_for("abd", "secret-one")
    assert one != share_links.token_for("abc", "secret-two")
    assert share_links.token_hash(one) != one
    assert len(share_links.token_hash(one)) == 64
    assert not share_links.well_formed("short")
    assert not share_links.well_formed(one[:-1] + "!")


def test_withheld_transcripts_never_count_as_ready():
    media = [
        _media("a", "AUDIO", transcriptText="secret words"),
        _media("b", "AUDIO", transcriptStatus="FAILED"),
        _media("c", "VIDEO", transcriptStatus="PROCESSING"),
        _media("d", "AUDIO"),
        _media("e", "IMAGE", transcriptText="ignored"),
    ]
    counts = share_snapshot.transcript_states(media, {}, {"a"})
    assert counts == {"ready": 0, "translating": 1, "failed": 1, "none": 1}
    flags = {"a": {"mediaType": "AUDIO", "transcriptStatus": None, "hasText": True, "translating": True}}
    assert share_snapshot.transcript_states(media[:1], flags, set())["translating"] == 1
