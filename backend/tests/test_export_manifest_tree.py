import asyncio
from types import SimpleNamespace
from typing import Any

import pytest

import app.services.stage_definitions  # noqa: F401  - installs the stage registry
from app.api.routes import export


class Row(SimpleNamespace):
    def __getattr__(self, name: str) -> Any:
        if name.startswith("__"):
            raise AttributeError(name)
        return None


class _Delegate:
    def __init__(self, rows: list[Any]) -> None:
        self._rows = rows

    async def find_many(self, **_kwargs: Any) -> list[Any]:
        return list(self._rows)

    async def count(self, **_kwargs: Any) -> int:
        return len(self._rows)


class _DB:
    def __init__(self, **tables: list[Any]) -> None:
        for name in (
            "workshop",
            "artisan",
            "productdocumentation",
            "tooldocumentation",
            "questionnaireinterview",
            "process",
            "mediafile",
            "designworkshop",
            "dwstageentry",
        ):
            setattr(self, name, _Delegate(tables.get(name, [])))


ADMIN = Row(id="user-1", role="ADMIN", email="admin@example.test", name="Admin")


async def _manifest(monkeypatch, **tables: list[Any]) -> dict[str, Any]:
    async def _open_where(*_args: Any, **_kwargs: Any) -> dict[str, Any]:
        return {}

    monkeypatch.setattr(export, "db", _DB(**tables))
    monkeypatch.setattr(export, "owned_or_granted_where", _open_where)
    monkeypatch.setattr(export, "can_download_dataset", lambda _user: True)
    return await export.dataset_manifest(current_user=ADMIN)


def _paths(manifest: dict[str, Any]) -> list[str]:
    return [f["path"] for f in manifest["files"]]


def _stranger() -> Row:
    return Row(id="a-stranger", name="Kamla Devi", place="Bagru", workshopId=None, craftId=None)


def _reached() -> Row:
    return Row(id="a-reached", name="Sita Bai", place="Sanganer", workshopId="w-1", craftId=None)


def _workshop() -> Row:
    return Row(id="w-1", title="Block printing workshop", place="Bagru", crafts=[], artisans=[])


@pytest.mark.parametrize("with_workshop", [False, True])
def test_an_artisan_no_workshop_reaches_still_gets_a_folder(monkeypatch, with_workshop):
    manifest = asyncio.run(
        _manifest(
            monkeypatch,
            workshop=[_workshop()] if with_workshop else [],
            artisan=[_stranger()],
        )
    )
    assert "_Unlinked/_Artisans/Kamla Devi/details.txt" in _paths(manifest)


def test_an_artisan_a_workshop_does_reach_is_filed_under_it_and_not_twice(monkeypatch):
    manifest = asyncio.run(
        _manifest(monkeypatch, workshop=[_workshop()], artisan=[_reached(), _stranger()])
    )
    paths = _paths(manifest)
    assert "Workshops/Block printing workshop/No craft/Sita Bai/details.txt" in paths
    assert "_Unlinked/_Artisans/Sita Bai/details.txt" not in paths
    assert "_Unlinked/Sita Bai/details.txt" not in paths
    assert "_Unlinked/_Artisans/Kamla Devi/details.txt" in paths


def test_two_unlinked_artisans_sharing_a_name_do_not_share_a_folder(monkeypatch):
    twin = Row(id="a-twin", name="Kamla Devi", place="Chittorgarh", workshopId=None, craftId=None)
    manifest = asyncio.run(_manifest(monkeypatch, artisan=[_stranger(), twin]))
    paths = _paths(manifest)
    assert "_Unlinked/_Artisans/Kamla Devi/details.txt" in paths
    assert "_Unlinked/_Artisans/Kamla Devi (2)/details.txt" in paths


def test_a_stray_record_is_never_absorbed_into_an_unlinked_artisans_folder(monkeypatch):
    twin = Row(id="a-twin", name="Kamla Devi", place="Sanganer", workshopId="w-1", craftId=None)
    hers_not = Row(
        id="p-twin",
        productName="Indigo yardage",
        artisanId="a-twin",
        artisanName="Kamla Devi",
        workshopId=None,
    )
    nobodys = Row(
        id="p-loose",
        productName="Mud-resist scarf",
        artisanId=None,
        artisanName="Kamla Devi",
        workshopId=None,
    )
    manifest = asyncio.run(
        _manifest(
            monkeypatch,
            workshop=[_workshop()],
            artisan=[_stranger(), twin],
            productdocumentation=[hers_not, nobodys],
        )
    )
    paths = _paths(manifest)

    stranger_dir = next(
        f["path"][: -len("/details.txt")]
        for f in manifest["files"]
        if f["path"].startswith("_Unlinked")
        and f["path"].endswith("/details.txt")
        and "Bagru" in (f.get("content") or "")
    )
    intruders = [
        p
        for p in paths
        if p.startswith(f"{stranger_dir}/")
        and ("Indigo yardage" in p or "Mud-resist scarf" in p)
    ]
    assert not intruders, f"another artisan's records were filed inside {stranger_dir}: {intruders}"

    assert "_Unlinked/Kamla Devi/Products/Indigo yardage/details.txt" in paths
    assert "_Unlinked/Kamla Devi/Products/Mud-resist scarf/details.txt" in paths
    assert f"{stranger_dir}/details.txt" in paths


def _keyed_photo(artisan_id: str, filename: str, *, url: str | None, key: str | None) -> Row:
    return Row(
        id=f"m-{filename}",
        artisanId=artisan_id,
        originalFilename=filename,
        mimeType="image/jpeg",
        url=url,
        objectKey=key,
        linkedRecordType=None,
        linkedRecordId=None,
    )


def _signing(monkeypatch) -> None:
    monkeypatch.setattr(
        export,
        "presign_get_url",
        lambda key, *, filename, mime_type, expires_in: f"https://signed.test/{key}?exp={expires_in}",
    )


def test_a_signing_failure_is_counted_and_does_not_500_the_whole_archive(monkeypatch):
    def _explode(*_a, **_k):
        raise RuntimeError("no AWS credentials configured")

    monkeypatch.setattr(export, "presign_get_url", _explode)
    manifest = asyncio.run(
        _manifest(
            monkeypatch,
            artisan=[_stranger()],
            mediafile=[_keyed_photo("a-stranger", "portrait.jpg", url=None, key="media/u/1/p.jpg")],
        )
    )
    assert "_Unlinked/_Artisans/Kamla Devi/portrait.jpg" not in _paths(manifest)
    assert manifest["skippedMedia"] == 1
    assert manifest["truncated"] is True


def test_a_row_with_neither_a_url_nor_a_key_is_counted_rather_than_dropped(monkeypatch):
    _signing(monkeypatch)
    manifest = asyncio.run(
        _manifest(
            monkeypatch,
            artisan=[_stranger()],
            mediafile=[_keyed_photo("a-stranger", "lost.jpg", url=None, key=None)],
        )
    )
    assert "_Unlinked/_Artisans/Kamla Devi/lost.jpg" not in _paths(manifest)
    assert manifest["skippedMedia"] == 1
    assert manifest["truncated"] is True


def _step_photo(step_id: str, filename: str, *, workshop_id: str | None = "w-1") -> Row:
    return Row(
        id=f"m-{filename}",
        originalFilename=filename,
        mimeType="image/jpeg",
        url=f"https://objects.test/{filename}",
        objectKey=f"media/{filename}",
        workshopId=workshop_id,
        linkedRecordType="processstep",
        linkedRecordId=step_id,
    )


def test_an_upload_attached_to_nothing_at_all_is_filed_too(monkeypatch):
    loose = Row(
        id="m-loose",
        originalFilename="notebook.jpg",
        mimeType="image/jpeg",
        url="https://objects.test/notebook.jpg",
        objectKey="media/notebook.jpg",
        linkedRecordType=None,
        linkedRecordId=None,
    )
    manifest = asyncio.run(_owner_manifest(monkeypatch, None, mediafile=[loose]))
    assert "_Unlinked/_Detached files/notebook.jpg" in _paths(manifest)
    assert manifest["totalMedia"] == 1


async def _owner_manifest(monkeypatch, scope: Any, **tables: list[Any]) -> dict[str, Any]:
    async def _scope(*_args: Any, **_kwargs: Any) -> Any:
        return scope

    async def _open_where(*_args: Any, **_kwargs: Any) -> dict[str, Any]:
        return {}

    monkeypatch.setattr(export, "db", _DB(**tables))
    monkeypatch.setattr(export, "owner_download_scope", _scope)
    monkeypatch.setattr(export, "owned_or_granted_where", _open_where)
    monkeypatch.setattr(export, "can_download_dataset", lambda _user: True)
    return await export.dataset_manifest(ownerId="owner-1", current_user=ADMIN)


def test_a_subset_grantee_is_not_handed_the_files_of_records_outside_their_grant(monkeypatch):
    manifest = asyncio.run(
        _owner_manifest(
            monkeypatch,
            {"artisan": {"a-reached"}},
            workshop=[_workshop()],
            artisan=[_reached()],
            mediafile=[_step_photo("s-dead", "step.jpg")],
        )
    )
    assert not any(p.startswith("_Unlinked/_Detached files/") for p in _paths(manifest))
    assert manifest["totalMedia"] == 0


def _content(manifest: dict[str, Any], path: str) -> str:
    return next(f["content"] for f in manifest["files"] if f["path"] == path)


def _dw(**kw: Any) -> Row:
    base = {
        "id": "dw-1",
        "title": "Bagru indigo fortnight",
        "workshopCode": "DW-01",
        "craftName": "Block printing",
        "state": "Rajasthan",
        "deletedAt": None,
    }
    base.update(kw)
    return Row(**base)


def _entry(entity_key: str, data: dict[str, Any], entry_id: str = "e-1", ordinal: int = 0) -> Row:
    return Row(
        id=entry_id,
        designWorkshopId="dw-1",
        entityKey=entity_key,
        data=data,
        ordinal=ordinal,
        deletedAt=None,
    )


async def _dw_manifest(
    monkeypatch,
    *,
    may_export: bool = True,
    may_view: bool = True,
    owner_id: str | None = None,
    **tables: list[Any],
) -> dict[str, Any]:
    async def _open_where(*_args: Any, **_kwargs: Any) -> dict[str, Any]:
        return {}

    async def _owner_scope(*_args: Any, **_kwargs: Any) -> None:
        return None

    monkeypatch.setattr(export, "db", _DB(**tables))
    monkeypatch.setattr(export, "owned_or_granted_where", _open_where)
    monkeypatch.setattr(export, "owner_download_scope", _owner_scope)
    monkeypatch.setattr(export, "can_download_dataset", lambda _user: True)
    monkeypatch.setattr(export, "can_export_design_workshop_data", lambda _user: may_export)
    monkeypatch.setattr(export, "can_view_design_workshop_data", lambda _user: may_view)
    return await export.dataset_manifest(ownerId=owner_id, current_user=ADMIN)


class TestDesignWorkshopHalf:
    def test_rows_this_build_cannot_describe_are_named_rather_than_dropped(self, monkeypatch):
        manifest = asyncio.run(
            _dw_manifest(
                monkeypatch,
                designworkshop=[_dw()],
                dwstageentry=[_entry("somethingNewer", {"x": 1})],
            )
        )
        note = _content(manifest, "Design workshops/Bagru indigo fortnight/not-shown.txt")
        assert "somethingNewer" in note

    def test_an_owner_scoped_export_carries_no_design_workshops(self, monkeypatch):
        manifest = asyncio.run(
            _dw_manifest(monkeypatch, owner_id="user-9", designworkshop=[_dw()])
        )
        assert not any(p.startswith("Design workshops") for p in _paths(manifest))
