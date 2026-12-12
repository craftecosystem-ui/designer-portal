import pathlib
import re

import app.services.stage_definitions  # noqa: F401
from app.services.design_ratings import (
    MAX_SCORE,
    MIN_SCORE,
    RATING_TABLE,
)
from app.services.stage_schema import (
    ENUMS,
    stage_by_number,
)

BACKEND = pathlib.Path(__file__).resolve().parents[1]
SCHEMA_PRISMA = BACKEND / "prisma" / "schema.prisma"
MIGRATION = (
    BACKEND / "prisma" / "migrations" / "20260822120000_dw_review_rating_ledger" / "migration.sql"
)
APP = BACKEND / "app"


def _entity(stage_number: int, entity_key: str):
    entity = stage_by_number(stage_number).entity(entity_key)
    assert entity is not None, f"stage {stage_number} has no {entity_key!r} entity"
    return entity


def _prisma_model_block(name: str) -> str:
    text = SCHEMA_PRISMA.read_text(encoding="utf-8")
    match = re.search(rf"^model {name} \{{(.*?)^\}}", text, re.DOTALL | re.MULTILINE)
    assert match, f"model {name} is not in schema.prisma"
    return match.group(1)


def test_the_dead_rank_column_is_retired_and_its_key_is_not_reused():
    field = _entity(12, "sketchReview").field("rank")
    assert field is not None, "the key must survive its retirement; it is never reused"
    assert field.deprecated
    assert field.replaced_by == "_ordinal"


def test_the_score_range_in_sql_is_the_scale_the_registry_offers():
    assert sorted(ENUMS["QUALITY_RATING"]) == ["1", "2", "3", "4", "5"]
    assert (MIN_SCORE, MAX_SCORE) == (1, 5)
    assert '"score" BETWEEN 1 AND 5' in MIGRATION.read_text(encoding="utf-8")


def test_one_person_cannot_file_five_ratings_of_the_same_thing_in_one_round():
    assert "@@unique([stageEntryId, reviewerId, round])" in _prisma_model_block(RATING_TABLE)
    sql = MIGRATION.read_text(encoding="utf-8")
    assert 'CREATE UNIQUE INDEX IF NOT EXISTS "DwReviewRating_stageEntryId_reviewerId_round_key"' in sql
    assert 'ON "DwReviewRating"("stageEntryId", "reviewerId", "round")' in sql


def test_the_reviewer_is_a_real_account_that_cannot_be_deleted_out_from_under_the_row():
    block = _prisma_model_block(RATING_TABLE)
    assert 'reviewer User @relation("DwReviewRatingReviewer"' in block
    assert "onDelete: Restrict" in block
    sql = MIGRATION.read_text(encoding="utf-8")
    assert 'REFERENCES "User"("id")\n      ON DELETE RESTRICT' in sql


def test_the_two_parents_cascade_and_the_soft_delete_is_why_that_is_safe():
    block = _prisma_model_block(RATING_TABLE)
    assert 'designWorkshop DesignWorkshop @relation("DesignWorkshopReviewRatings"' in block
    assert 'stageEntry     DwStageEntry   @relation("DwStageEntryReviewRatings"' in block
    assert block.count("onDelete: Cascade") == 2

    hard_deletes = [
        path
        for path in APP.rglob("*.py")
        if re.search(r"db\.dwstageentry\.delete", path.read_text(encoding="utf-8"))
    ]
    assert hard_deletes == [], (
        "a stage entry is now hard-deleted somewhere, which CASCADEs its ratings away: "
        f"{[str(p) for p in hard_deletes]}"
    )
