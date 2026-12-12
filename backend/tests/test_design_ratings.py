import asyncio
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from app.services.design_ratings import (
    MAX_DEVICE_CLOCK_SKEW,
    MIN_SCORE,
    RATING_DELEGATE,
    RATING_TABLE,
    Operation,
    RatingRound,
    RatingRuleViolation,
    RatingSubject,
    RatingSubjectGone,
    RatingWritePlan,
    access_for,
    rating_payload,
    rating_plan,
    visible_rows,
)

ALL_ROLES = ("MASTER_ADMIN", "ADMIN", "DESIGNER", "PROFESSOR", "RESEARCHER")

DESIGN_ROLES = ("MASTER_ADMIN", "ADMIN", "DESIGNER")
ADMIN_ROLES = ("MASTER_ADMIN", "ADMIN")

RATER = "usr-rater"
AUTHOR = "usr-author"
CREATOR = "usr-creator"

NOW = datetime(2026, 8, 20, 9, 0, tzinfo=UTC)


def user(role: str, user_id: str = RATER) -> SimpleNamespace:
    return SimpleNamespace(id=user_id, role=role)


def subject(
    *,
    author_id: str | None = AUTHOR,
    workshop_author_id: str | None = CREATOR,
    pool_open: bool = False,
    entry_id: str = "entry-1",
    ordinal: int = 0,
) -> RatingSubject:
    return RatingSubject(
        entry_id=entry_id,
        entity_key="prototype",
        workshop_id="wk-1",
        pool_open=pool_open,
        label="Kansa bowl",
        ordinal=ordinal,
        author_id=author_id,
        workshop_author_id=workshop_author_id,
    )


def ledger_row(
    *,
    rating_id: str = "rat-1",
    reviewer_id: str = RATER,
    score: int = 4,
    entry_id: str = "entry-1",
    rated_at: datetime | None = None,
    created: datetime | None = None,
) -> SimpleNamespace:
    return SimpleNamespace(
        id=rating_id,
        stageEntryId=entry_id,
        entityKey="prototype",
        designWorkshopId="wk-1",
        round="PEER",
        reviewerId=reviewer_id,
        score=score,
        comment="Rim is heavy",
        suggestion="Thin the rim by 2 mm",
        ratedAt=rated_at,
        createdAt=created or NOW,
        updatedAt=created or NOW,
    )


def matrix_cases():
    for role in ALL_ROLES:
        for member in (False, True):
            for own in (False, True):
                for runs_workshop in (False, True):
                    for round_ in (RatingRound.PEER, RatingRound.POOL):
                        for opened in (False, True):
                            yield role, member, own, runs_workshop, round_, opened


MATRIX = tuple(matrix_cases())

AXES = ("role", "member", "own", "runs_workshop", "round_", "opened")


def access_of(role, member, own, runs_workshop, round_, opened):
    return access_for(
        subject(
            author_id=RATER if own else AUTHOR,
            workshop_author_id=RATER if runs_workshop else CREATOR,
            pool_open=opened,
        ),
        user(role),
        round_,
        is_member=member,
    )


@pytest.mark.parametrize(AXES, MATRIX)
def test_no_role_outside_the_design_workshop_set_is_given_anything(
    role, member, own, runs_workshop, round_, opened
):
    if role in DESIGN_ROLES:
        return
    access = access_of(role, member, own, runs_workshop, round_, opened)
    assert not access.in_round
    assert not access.may_rate
    assert not access.may_read_ledger
    assert not access.sees_rater_identity
    assert not access.visible


@pytest.mark.parametrize(AXES, MATRIX)
def test_the_ledger_is_exactly_admins_and_the_records_own_author(
    role, member, own, runs_workshop, round_, opened
):
    access = access_of(role, member, own, runs_workshop, round_, opened)
    if role not in DESIGN_ROLES:
        assert not access.may_read_ledger
        return
    assert access.may_read_ledger is (role in ADMIN_ROLES or own or runs_workshop)


@pytest.mark.parametrize(AXES, MATRIX)
def test_a_name_is_never_shown_to_somebody_who_may_not_read_the_ledger(
    role, member, own, runs_workshop, round_, opened
):
    access = access_of(role, member, own, runs_workshop, round_, opened)
    assert not access.sees_rater_identity or access.may_read_ledger


@pytest.mark.parametrize(AXES, MATRIX)
def test_may_rate_never_exceeds_being_in_the_round(
    role, member, own, runs_workshop, round_, opened
):
    access = access_of(role, member, own, runs_workshop, round_, opened)
    assert not access.may_rate or access.in_round
    if access.is_author:
        assert not access.may_rate
    elif access.in_round:
        assert access.may_rate


@pytest.mark.parametrize(AXES, MATRIX)
def test_a_piece_still_in_peer_review_admits_nobody_new_to_the_pool(
    role, member, own, runs_workshop, round_, opened
):
    if round_ is not RatingRound.POOL or opened:
        return
    access = access_of(role, member, own, runs_workshop, round_, opened)
    admitted = role in DESIGN_ROLES and (member or role in ADMIN_ROLES)
    assert access.in_round is admitted


def test_a_designer_may_not_rate_their_own_prototype():
    access = access_for(
        subject(author_id=RATER, pool_open=True), user("DESIGNER"), RatingRound.POOL,
        is_member=True,
    )
    assert not access.may_rate
    assert access.visible
    assert access.may_read_ledger


def test_a_peer_gets_only_their_own_row_out_of_the_ledger():
    access = access_for(subject(), user("DESIGNER"), RatingRound.PEER, is_member=True)
    rows = [
        ledger_row(rating_id="mine", reviewer_id=RATER),
        ledger_row(rating_id="theirs", reviewer_id="usr-other"),
    ]
    shown = visible_rows(rows, viewer_id=RATER, access=access)
    assert [row.id for row in shown] == ["mine"]


def test_a_row_a_peer_may_see_carries_no_other_persons_name():
    access = access_for(subject(), user("DESIGNER"), RatingRound.PEER, is_member=True)
    theirs = rating_payload(
        ledger_row(reviewer_id="usr-other"), viewer_id=RATER, access=access
    )
    mine = rating_payload(ledger_row(reviewer_id=RATER), viewer_id=RATER, access=access)

    assert "reviewerId" not in theirs
    assert theirs["score"] == 4
    assert theirs["mine"] is False

    assert mine["reviewerId"] == RATER
    assert mine["mine"] is True


def test_a_rating_cannot_be_planned_into_a_stage_row():
    with pytest.raises(RatingRuleViolation) as raised:
        RatingWritePlan(
            table="DwStageEntry", operation=Operation.CREATE, data={"score": 5}
        )
    assert "DwStageEntry" in str(raised.value)
    assert RATING_TABLE in str(raised.value)


def test_an_update_must_name_the_single_row_it_changes():
    with pytest.raises(RatingRuleViolation):
        RatingWritePlan(table=RATING_TABLE, operation=Operation.UPDATE, data={"score": 5})
    with pytest.raises(RatingRuleViolation):
        RatingWritePlan(
            table=RATING_TABLE,
            operation=Operation.CREATE,
            data={"score": 5},
            where={"id": "rat-1"},
        )


def _plan(**overrides):
    args = {
        "subject": subject(),
        "round_": RatingRound.PEER,
        "reviewer_id": RATER,
        "score": 4,
        "comment": "Rim is heavy",
        "suggestion": None,
        "at": NOW,
        "rated_at": None,
        "existing": None,
    }
    args.update(overrides)
    return rating_plan(**args)


def test_the_same_capture_arriving_twice_writes_nothing():
    moment = NOW - timedelta(days=3)
    stored = ledger_row(rated_at=moment, score=4)
    outcome = _plan(existing=stored, score=4, rated_at=moment)
    assert outcome.replayed is True
    assert outcome.plan is None
    assert outcome.existing_id == "rat-1"


def test_a_replay_carrying_a_stale_score_does_not_overwrite_the_amendment():
    original = NOW - timedelta(days=3)
    amendment = NOW - timedelta(days=2)
    amended = ledger_row(rated_at=amendment, score=3)
    late = _plan(existing=amended, score=5, rated_at=original)
    assert late.plan is None
    assert late.replayed is True


@pytest.mark.parametrize("score", [MIN_SCORE - 1, 0, -3])
def test_a_score_outside_the_scale_is_refused(score):
    with pytest.raises(RatingRuleViolation):
        _plan(score=score)


def test_a_boolean_is_not_a_score():
    with pytest.raises(RatingRuleViolation):
        _plan(score=True)


def test_a_rating_with_no_reviewer_is_refused():
    with pytest.raises(RatingRuleViolation):
        _plan(reviewer_id="")


def test_a_device_clock_in_the_future_is_refused_rather_than_corrected():
    with pytest.raises(RatingRuleViolation):
        _plan(rated_at=NOW + MAX_DEVICE_CLOCK_SKEW + timedelta(minutes=1))


def test_a_row_that_vanished_between_the_read_and_the_write_is_a_refusal_and_not_a_crash():
    class _Vanishing:
        async def update(self, **_kwargs):
            return None

        async def find_unique(self, **_kwargs):
            return None

    delegate = _Vanishing()

    def run(coro):
        return asyncio.run(coro)

    stored = ledger_row(rated_at=NOW - timedelta(days=2), score=5)
    amendment = _plan(existing=stored, score=3, rated_at=NOW - timedelta(days=1))
    assert amendment.plan is not None and amendment.plan.operation is Operation.UPDATE

    with pytest.raises(RatingSubjectGone):
        run(_apply_against(delegate, amendment))

    replay = _plan(existing=stored, score=5, rated_at=NOW - timedelta(days=2))
    assert replay.plan is None and replay.replayed is True
    with pytest.raises(RatingSubjectGone):
        run(_apply_against(delegate, replay))

    assert issubclass(RatingSubjectGone, RatingRuleViolation)


async def _apply_against(delegate, outcome):
    import app.services.design_ratings as module

    original = module.db
    module.db = SimpleNamespace(**{RATING_DELEGATE: delegate})
    try:
        return await module.apply_rating(outcome)
    finally:
        module.db = original
