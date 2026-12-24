from __future__ import annotations

import pytest

from app.services.aadhaar.names import match_names


@pytest.mark.parametrize(
    ("signed", "recorded"),
    [
        ("R. Meena", "Rajesh Meena"),
        ("Lakshmi Bai", "Laxmi Bai"),
        ("Gita Devi Prajapati", "Gita Devi"),
    ],
)
def test_names_that_are_the_same_person_match(signed, recorded):
    assert match_names(signed, recorded).matched


@pytest.mark.parametrize(
    ("signed", "recorded"),
    [
        ("Rajesh Meena", "Suresh Meena"),
        ("Devi", "Kamla Devi Prajapati"),
        ("", "Kamla Devi"),
    ],
)
def test_names_that_are_different_people_do_not(signed, recorded):
    assert not match_names(signed, recorded).matched
