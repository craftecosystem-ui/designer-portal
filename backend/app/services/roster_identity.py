from __future__ import annotations

import copy
from typing import Any

from app.core.db import db
from app.services.artisan_identity import is_identity_mask, is_mask_of
from app.services.entry_provenance import entry_provenance
from app.services.records import identity_number_shown
from app.services.stage_schema import REFERENCE_HYDRATION

ROSTER_IDENTITY_FIELDS: dict[str, tuple[str, ...]] = {"participant": ("artisanCardNo",)}

ARTISAN_NUMBER = "pehchanCardNumber"

LINKED_NUMBERS: dict[str, tuple[tuple[str, str], ...]] = {
    entity_key: tuple(
        (target, ref_key)
        for path, mapping in REFERENCE_HYDRATION.items()
        if path.partition(".")[0] == entity_key
        for source, target in mapping.items()
        if source == ARTISAN_NUMBER and target in keys
        for ref_key in (path.partition(".")[2],)
    )
    for entity_key, keys in ROSTER_IDENTITY_FIELDS.items()
}


def recorded_by(row: Any, key: str) -> str | None:
    stamp = entry_provenance(row).get(key)
    if isinstance(stamp, dict):
        return stamp.get("by") or None
    return getattr(row, "createdById", None)


def _row_shown_to(viewer: Any, row: Any) -> Any:
    keys = ROSTER_IDENTITY_FIELDS.get(getattr(row, "entityKey", None) or "", ())
    data = getattr(row, "data", None)
    if not keys or not isinstance(data, dict) or not any(data.get(key) for key in keys):
        return row
    shown = dict(data)
    for key in keys:
        if shown.get(key):
            shown[key] = identity_number_shown(shown[key], viewer, recorded_by=recorded_by(row, key))
    return _with_data(row, shown)


def _sees_every_number(viewer: Any) -> bool:
    from app.core.deps import has_rank

    return viewer is not None and has_rank(viewer, "PROFESSOR")


def _linked_masks(entity_key: str, data: Any) -> list[tuple[str, str]]:
    if not isinstance(data, dict):
        return []
    found: list[tuple[str, str]] = []
    for key, ref_key in LINKED_NUMBERS.get(entity_key, ()):
        shown, ref = data.get(key), data.get(ref_key)
        if isinstance(shown, str) and is_identity_mask(shown) and isinstance(ref, str) and ref:
            found.append((key, ref))
    return found


async def _linked_numbers(artisan_ids: set[str]) -> dict[str, str]:
    if not artisan_ids:
        return {}
    rows = await db.artisan.find_many(where={"id": {"in": sorted(artisan_ids)}})
    numbers: dict[str, str] = {}
    for row in rows:
        number = getattr(row, ARTISAN_NUMBER, None)
        if isinstance(number, str) and number:
            numbers[row.id] = number
    return numbers


def _unmasked(data: dict[str, Any], pairs: list[tuple[str, str]], numbers: dict[str, str]) -> dict[str, Any]:
    shown = dict(data)
    for key, ref in pairs:
        number = numbers.get(ref)
        if number and is_mask_of(shown[key], number):
            shown[key] = number
    return shown


def _with_data(row: Any, data: dict[str, Any]) -> Any:
    if hasattr(row, "model_copy"):
        return row.model_copy(update={"data": data})
    clone = copy.copy(row)
    clone.data = data
    return clone


async def entries_shown_to(viewer: Any, rows: list[Any]) -> list[Any]:
    if not _sees_every_number(viewer):
        return [_row_shown_to(viewer, row) for row in rows]
    linked = [(row, _linked_masks(getattr(row, "entityKey", None) or "", row.data)) for row in rows]
    numbers = await _linked_numbers({ref for _, pairs in linked for _, ref in pairs})
    if not numbers:
        return rows
    return [_with_data(row, _unmasked(row.data, pairs, numbers)) if pairs else row for row, pairs in linked]


async def snapshot_shown_to(viewer: Any, stages: dict[str, Any]) -> dict[str, Any]:
    every = _sees_every_number(viewer)
    rows: list[tuple[dict[str, Any], list[tuple[str, str]]]] = []
    for bucket in stages.values():
        collections = bucket.get("collections") if isinstance(bucket, dict) else None
        if not isinstance(collections, dict):
            continue
        for entity_key, keys in ROSTER_IDENTITY_FIELDS.items():
            for data in collections.get(entity_key) or ():
                if not isinstance(data, dict):
                    continue
                if every:
                    rows.append((data, _linked_masks(entity_key, data)))
                    continue
                for key in keys:
                    if data.get(key):
                        data[key] = identity_number_shown(data[key], viewer)
    numbers = await _linked_numbers({ref for _, pairs in rows for _, ref in pairs})
    for data, pairs in rows:
        if pairs:
            data.update(_unmasked(data, pairs, numbers))
    return stages


def keep_stored_numbers(entity_key: str, data: dict[str, Any], stored: dict[str, Any]) -> None:
    linked = dict(LINKED_NUMBERS.get(entity_key, ()))
    for key in ROSTER_IDENTITY_FIELDS.get(entity_key, ()):
        sent, kept = data.get(key), stored.get(key)
        if not isinstance(sent, str) or not isinstance(kept, str) or sent == kept:
            continue
        mask_sent_back = is_identity_mask(sent) and not is_identity_mask(kept) and is_mask_of(sent, kept)
        ref_key = linked.get(key)
        linked_number_sent_back = (
            ref_key is not None
            and bool(data.get(ref_key))
            and data.get(ref_key) == stored.get(ref_key)
            and is_identity_mask(kept)
            and not is_identity_mask(sent)
            and is_mask_of(kept, sent)
        )
        if mask_sent_back or linked_number_sent_back:
            data[key] = kept
