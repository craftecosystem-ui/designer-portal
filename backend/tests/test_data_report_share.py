from __future__ import annotations

import json
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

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


@pytest.mark.parametrize("value", [0, 2.5, True])
def test_expiry_days_refuse_out_of_range(value):
    with pytest.raises(share_links.Invalid):
        share_links.days_of(value)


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


def test_snapshot_carries_numbers_only():
    media = [
        _media("a", "AUDIO", size=100, transcriptText="private story"),
        _media("b", "IMAGE", size=50),
    ]
    records = {"artisans": [SimpleNamespace(id="x")], "interviews": [SimpleNamespace(id="i")], "media": media}
    snap = share_snapshot.assemble(
        title="Bagru",
        crumbs=["Repository", "By workshop", "Bagru"],
        generated_by="Kamla",
        generated_at=NOW,
        data_version="7",
        media=media,
        records=records,
        flags={},
        withheld={"a"},
        sections=[{"key": "A", "label": "Life", "questions": [("q1", "One")]}],
        answered_by_unit=[{"q1"}],
        truncated=False,
    )
    text = json.dumps(snap)
    assert "private story" not in text
    by_key = {k["key"]: k for k in snap["kpis"]}
    assert by_key["files"]["value"] == 1
    assert by_key["size"]["value"] == 50
    assert by_key["records"]["value"] == 2
    assert by_key["transcriptsReady"]["value"] == 0
    assert by_key["coverage"]["value"] == 100
    assert snap["withheldTranscripts"] == 1
    assert [c["key"] for c in snap["charts"]] == [
        "mediaByType",
        "recordingsOverTime",
        "completionBySection",
        "transcriptStatus",
    ]
    assert snap["portal"] in ("designer", "fieldRepository")
