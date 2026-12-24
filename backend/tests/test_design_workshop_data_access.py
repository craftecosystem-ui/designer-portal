

import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.core.deps import (
    DESIGN_WORKSHOP_DATA_EXPORT_ROLES,
    DESIGN_WORKSHOP_DATA_VIEW_ROLES,
    can_download_dataset,
    can_export_design_workshop_data,
    can_view_design_workshop_data,
)
from app.services.record_filters import (
    DESIGN_WORKSHOP_STAGE_RELATION,
    design_workshop_stage_text_clause,
    design_workshop_where,
)


class _User:
    def __init__(self, role: str, *, can_download_dataset: bool = False) -> None:
        self.role = role
        self.id = "u1"
        self.canDownloadDataset = can_download_dataset


def test_exporting_is_strictly_narrower_than_viewing() -> None:
    assert DESIGN_WORKSHOP_DATA_EXPORT_ROLES < DESIGN_WORKSHOP_DATA_VIEW_ROLES
    professor = _User("PROFESSOR")
    assert can_view_design_workshop_data(professor)
    assert not can_export_design_workshop_data(professor)


def test_a_granted_researcher_reaches_data_and_not_design_workshops() -> None:
    granted = _User("RESEARCHER", can_download_dataset=True)
    assert can_download_dataset(granted), "the grant must still open /data itself"
    assert not can_view_design_workshop_data(granted)
    assert not can_export_design_workshop_data(granted)


def test_inspector_sits_below_the_view_set() -> None:
    assert not can_view_design_workshop_data(_User("INSPECTOR"))
    assert "INSPECTOR" not in DESIGN_WORKSHOP_DATA_VIEW_ROLES


def test_a_deleted_design_workshop_can_never_come_back_from_search() -> None:
    where = design_workshop_where({})
    assert {"deletedAt": None} in where["AND"]


def test_a_stage_answer_of_a_DELETED_row_can_never_match() -> None:
    clause = design_workshop_stage_text_clause("indigo")
    assert clause[DESIGN_WORKSHOP_STAGE_RELATION]["some"]["deletedAt"] is None
