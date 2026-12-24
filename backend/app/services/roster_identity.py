from __future__ import annotations

import copy
from typing import Any

from app.core.db import db
from app.services.artisan_identity import (
    former_pehchan_codes,
    held_pehchan,
    is_identity_mask,
    is_mask_of,
)
from app.services.entry_provenance import entry_provenance
from app.services.records import identity_number_shown
from app.services.stage_schema import REFERENCE_HYDRATION

ROSTER_IDENTITY_FIELDS: dict[str, tuple[str, ...]] = {"participant": ("artisanCardNo",)}

ARTISAN_NUMBER = "pehchanCardNumber"

LINKED_NUMBER_REFUSAL = (
    "This card number comes from the linked artisan record. Correct it on the artisan's page, "
    "or unlink the row first."
)

LINKED_REFUSAL_ROWS = "linkedNumberRefusals"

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


async def _linked_artisans(artisan_ids: set[str]) -> dict[str, tuple[str | None, list[str]]]:
    if not artisan_ids:
        return {}
    rows = await db.artisan.find_many(where={"id": {"in": sorted(artisan_ids)}})
    found: dict[str, tuple[str | None, list[str]]] = {}
    for row in rows:
        number = getattr(row, ARTISAN_NUMBER, None)
        found[row.id] = (
            number if isinstance(number, str) and number else None,
            former_pehchan_codes(getattr(row, "extraMetadata", None)),
        )
    return found


async def _linked_numbers(artisan_ids: set[str]) -> dict[str, str]:
    return {
        artisan_id: number
        for artisan_id, (number, _) in (await _linked_artisans(artisan_ids)).items()
        if number
    }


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


def _row_name(item: Any, position: int) -> str:
    entity = item.entity
    name = str(item.data.get(entity.label_field) or "").strip() if entity.label_field else ""
    row = f"{entity.title}, row {position}"
    return f"{row} ({name})" if name else row


async def settle_linked_numbers(user: Any, items: list[Any], errors: dict[str, Any]) -> list[str]:
    if not _sees_every_number(user):
        return []
    sent_back: list[tuple[Any, str, str, str, str]] = []
    positions: dict[int, int] = {}
    seen: dict[str, int] = {}
    for item in items:
        seen[item.entity.key] = positions[id(item)] = seen.get(item.entity.key, 0) + 1
        for key, ref_key in LINKED_NUMBERS.get(item.entity.key, ()):
            sent, kept, ref = item.data.get(key), item.previous.get(key), item.data.get(ref_key)
            if (
                isinstance(sent, str)
                and sent
                and not is_identity_mask(sent)
                and isinstance(kept, str)
                and is_identity_mask(kept)
                and isinstance(ref, str)
                and ref
                and ref == item.previous.get(ref_key)
            ):
                sent_back.append((item, key, ref, sent, kept))
    if not sent_back:
        return []
    artisans = await _linked_artisans({ref for _, _, ref, _, _ in sent_back})
    refused: list[str] = []
    for item, key, ref, sent, kept in sent_back:
        if ref not in artisans:
            continue
        item.data[key] = kept
        number, former = artisans[ref]
        if not held_pehchan(sent, number, former):
            errors.setdefault(item.error_scope, {})[key] = LINKED_NUMBER_REFUSAL
            refused.append(_row_name(item, positions[id(item)]))
    return list(dict.fromkeys(refused))


def refusal_message(rows: list[str], errors: dict[str, Any]) -> str:
    from app.core.validation_errors import rows_message
    from app.services.design_workshops import refused_answer_count

    linked = sum(
        1
        for fields in errors.values()
        if isinstance(fields, dict)
        for message in fields.values()
        if message == LINKED_NUMBER_REFUSAL
    )
    others = refused_answer_count(errors) - linked
    sentence = rows_message(rows, LINKED_NUMBER_REFUSAL)
    if others <= 0:
        return sentence
    plural = others != 1
    return (
        f"{sentence} {others} other answer{'s' if plural else ''} couldn't be saved; the old "
        f"{'values were' if plural else 'value was'} kept."
    )
