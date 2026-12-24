import pathlib

import app.services.stage_definitions  # noqa: F401
from app.services.design_ratings import (
    MAX_SCORE,
    MIN_SCORE,
)
from app.services.stage_schema import (
    ENUMS,
    stage_by_number,
)

BACKEND = pathlib.Path(__file__).resolve().parents[1]
MIGRATION = (
    BACKEND / "prisma" / "migrations" / "20260822120000_dw_review_rating_ledger" / "migration.sql"
)


def _entity(stage_number: int, entity_key: str):
    entity = stage_by_number(stage_number).entity(entity_key)
    assert entity is not None, f"stage {stage_number} has no {entity_key!r} entity"
    return entity


def test_the_dead_rank_column_is_retired_and_its_key_is_not_reused():
    field = _entity(12, "sketchReview").field("rank")
    assert field is not None, "the key must survive its retirement; it is never reused"
    assert field.deprecated
    assert field.replaced_by == "_ordinal"


def test_the_score_range_in_sql_is_the_scale_the_registry_offers():
    assert sorted(ENUMS["QUALITY_RATING"]) == ["1", "2", "3", "4", "5"]
    assert (MIN_SCORE, MAX_SCORE) == (1, 5)
    assert '"score" BETWEEN 1 AND 5' in MIGRATION.read_text(encoding="utf-8")
