from __future__ import annotations

import copy
from typing import Any

from app.services.artisan_identity import is_identity_mask, is_mask_of
from app.services.entry_provenance import entry_provenance
from app.services.records import identity_number_shown

ROSTER_IDENTITY_FIELDS: dict[str, tuple[str, ...]] = {"participant": ("artisanCardNo",)}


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
    if hasattr(row, "model_copy"):
        return row.model_copy(update={"data": shown})
    clone = copy.copy(row)
    clone.data = shown
    return clone


def entries_shown_to(viewer: Any, rows: list[Any]) -> list[Any]:
    return [_row_shown_to(viewer, row) for row in rows]


def snapshot_shown_to(viewer: Any, stages: dict[str, Any]) -> dict[str, Any]:
    for bucket in stages.values():
        collections = bucket.get("collections") if isinstance(bucket, dict) else None
        if not isinstance(collections, dict):
            continue
        for entity_key, keys in ROSTER_IDENTITY_FIELDS.items():
            for data in collections.get(entity_key) or ():
                for key in keys:
                    if isinstance(data, dict) and data.get(key):
                        data[key] = identity_number_shown(data[key], viewer)
    return stages


def keep_stored_numbers(entity_key: str, data: dict[str, Any], stored: dict[str, Any]) -> None:
    for key in ROSTER_IDENTITY_FIELDS.get(entity_key, ()):
        sent, kept = data.get(key), stored.get(key)
        if (
            isinstance(sent, str)
            and isinstance(kept, str)
            and is_identity_mask(sent)
            and not is_identity_mask(kept)
            and is_mask_of(sent, kept)
        ):
            data[key] = kept
