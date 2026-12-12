
from app.services.report_model import (
    clean_text,
)


def test_clean_text_drops_lone_surrogate():
    assert clean_text("ab" + chr(0xD83D) + "cd") == "abcd"


def test_clean_text_drops_c0_controls_but_keeps_tab_and_newline():
    assert clean_text("a" + chr(0x07) + "b") == "ab"
    assert clean_text("a\tb\nc") == "a\tb\nc"
