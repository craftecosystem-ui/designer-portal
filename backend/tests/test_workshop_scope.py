import asyncio

from app.services.record_filters import (
    RECORD_TYPES,
    UNASSIGNED_WORKSHOP,
    artisan_workshop_clause,
    bucket_workshop_clause,
    build_record_wheres,
    resolve_workshop_ids,
)


class FakeUser:
    def __init__(self, role: str = "RESEARCHER", user_id: str = "u1"):
        self.role = role
        self.id = user_id


USER = FakeUser()


def test_absent_means_every_workshop_not_none_of_them():
    assert resolve_workshop_ids(None) is None
    assert resolve_workshop_ids([]) is None
    assert resolve_workshop_ids(["  "]) is None
    assert resolve_workshop_ids([""]) is None


def test_an_impossible_selection_is_written_as_impossible_rather_than_dropped():
    wheres = asyncio.run(build_record_wheres(USER, workshop_ids=[UNASSIGNED_WORKSHOP]))
    assert wheres["workshops"]["AND"] == [{"id": {"in": []}}]
    assert wheres["artisans"]["AND"] == [artisan_workshop_clause([], True)]


_MATCHES_EVERYTHING = (None, {}, {"AND": []}, {"NOT": []})

_MATCHES_NOTHING = {"id": {"in": []}}


def test_an_unsatisfiable_scope_narrows_to_nothing_rather_than_quietly_widening_to_everything():
    assert all(shape is not None for shape in _MATCHES_EVERYTHING[1:])

    for bucket in ("artisans", "crafts", "products", "tools", "media", "workshops", "self"):
        clause = bucket_workshop_clause(bucket, [], False)
        assert clause not in _MATCHES_EVERYTHING, f"{bucket} dropped its filter"
        assert clause == _MATCHES_NOTHING, bucket

    for bucket in ("workshops", "self"):
        clause = bucket_workshop_clause(bucket, [], True)
        assert clause not in _MATCHES_EVERYTHING, f"{bucket} dropped its filter"
        assert clause == _MATCHES_NOTHING, bucket

    unknown = bucket_workshop_clause("questionnaireInterviews", ["w1"], False)
    assert unknown not in _MATCHES_EVERYTHING
    assert unknown == {"workshopId": {"in": ["w1"]}}
    assert bucket_workshop_clause("questionnaireInterviews", [], False) == _MATCHES_NOTHING


def test_the_scope_composes_with_a_free_text_search_rather_than_replacing_it():
    wheres = asyncio.run(build_record_wheres(USER, q="bagru", workshop_ids=["w1"]))
    for bucket in RECORD_TYPES:
        where = wheres[bucket]
        assert "OR" in where, f"{bucket} lost its text search"
        assert where["AND"], f"{bucket} lost its workshop scope"
