from datetime import date, timedelta

from app.services.dw_outcome_schedule import reminder_owed

DUE_ON = date(2027, 3, 15)


def _owed(status: str, count: int, reminded_on: date | None, days_after_due: int) -> int | None:
    return reminder_owed(
        status=status,
        due_on=DUE_ON,
        reminder_count=count,
        reminded_on=reminded_on,
        today=DUE_ON + timedelta(days=days_after_due),
    )


def test_a_designer_is_reminded_on_the_due_date_and_two_weeks_later_and_never_once_it_is_recorded():
    assert _owed("DUE", 0, None, -1) is None
    assert _owed("DUE", 0, None, 0) == 1
    assert _owed("DUE", 1, DUE_ON, 13) is None
    assert _owed("DUE", 1, DUE_ON, 14) == 2
    assert _owed("DUE", 2, DUE_ON + timedelta(days=14), 60) is None
    assert _owed("RECORDED", 0, None, 0) is None
    assert _owed("DUE", 0, None, 90) is None
