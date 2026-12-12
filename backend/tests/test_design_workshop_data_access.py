

import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.api.routes.data_browser import (
    Scope,
    _dw_withheld_sheet,
    _taxonomies_for,
)
from app.core.deps import (
    DESIGN_WORKSHOP_DATA_EXPORT_ROLES,
    DESIGN_WORKSHOP_DATA_VIEW_ROLES,
    DESIGN_WORKSHOP_ROLES,
    can_download_dataset,
    can_export_design_workshop_data,
    can_run_design_workshops,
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


def test_the_new_capability_does_not_widen_the_designer_set() -> None:
    assert "PROFESSOR" not in DESIGN_WORKSHOP_ROLES
    assert "INSPECTOR" not in DESIGN_WORKSHOP_ROLES, (
        "an inspector may not write inside a workshop it reviews; it reaches one by grant"
    )
    assert DESIGN_WORKSHOP_ROLES - {"DESIGNER"} <= DESIGN_WORKSHOP_DATA_VIEW_ROLES, (
        "a tier may write inside every workshop and cannot read the stage data — DESIGNER is the "
        "one exception and reaches its OWN workshops by grant rather than by this predicate"
    )
    assert not can_run_design_workshops(_User("PROFESSOR")), (
        "a professor must gain READ of research data and nothing at all inside a workshop"
    )
    assert not can_view_design_workshop_data(_User("DESIGNER")), (
        "a designer reaches their OWN workshops by grant; this predicate opens every workshop in "
        "the repository and is a different door"
    )


def test_inspector_sits_below_the_view_set() -> None:
    assert not can_view_design_workshop_data(_User("INSPECTOR"))
    assert "INSPECTOR" not in DESIGN_WORKSHOP_DATA_VIEW_ROLES


def test_the_taxonomy_is_hidden_from_an_account_that_may_not_read_it() -> None:
    ids = [t["id"] for t in _taxonomies_for(Scope(records={}, media={}, design_workshops=False))]
    assert "by-design-workshop" not in ids
    assert ids == ["by-workshop", "by-uploader", "by-type"], (
        "the other three taxonomies must be untouched for everybody"
    )
    with_access = [
        t["id"] for t in _taxonomies_for(Scope(records={}, media={}, design_workshops=True))
    ]
    assert "by-design-workshop" in with_access


def test_a_deleted_design_workshop_can_never_come_back_from_search() -> None:
    where = design_workshop_where({})
    assert {"deletedAt": None} in where["AND"]


def test_a_stage_answer_of_a_DELETED_row_can_never_match() -> None:
    clause = design_workshop_stage_text_clause("indigo")
    assert clause[DESIGN_WORKSHOP_STAGE_RELATION]["some"]["deletedAt"] is None


def test_a_withheld_workbook_names_what_it_is_missing() -> None:
    dropped = [
        {"name": "Design workshops", "rows": [[1], [2]]},
        {"name": "01 Workshop details", "rows": [[1]]},
    ]
    notice = _dw_withheld_sheet(dropped)
    assert [row[0] for row in notice["rows"]] == ["Design workshops", "01 Workshop details"]
    assert [row[1] for row in notice["rows"]] == [2, 1], "the row counts are the coverage answer"
    assert notice["truncated"], "the web viewer must render this as a banner, not as a data row"
    assert "admin" in (notice["truncatedNote"] or "").lower(), (
        "the note has to name who CAN export, or it is a refusal with no next move"
    )
