
import pytest

from app.services.subtitles import (
    Cue,
    SubtitleError,
    fit_cues,
    to_srt,
    to_vtt,
)


def test_a_cue_that_ends_before_it_starts_is_refused():
    with pytest.raises(SubtitleError) as refused:
        Cue(start=4.0, end=1.0, text="The dabu paste…")
    assert "before it starts" in str(refused.value)


def test_a_split_cue_never_leaves_the_file_out_of_time_order():
    cues = fit_cues([
        Cue(start=0.0, end=12.0, text="a long overlapping utterance " * 4),
        Cue(start=1.0, end=2.0, text="interjection"),
    ])
    starts = [cue.start for cue in cues]
    assert starts == sorted(starts), "the rendered file would run backwards at cue 3"

    blocks = to_srt(cues).strip().split("\n\n")
    stamps = [block.split("\n")[1].split(" --> ")[0] for block in blocks]
    assert stamps == sorted(stamps)


def test_webvtt_carries_its_mandatory_header_and_uses_a_full_stop():
    vtt = to_vtt([Cue(start=61.5, end=63.0, text="With gum and clay")])
    assert vtt.startswith("WEBVTT\n\n")
    assert "00:01:01.500 --> 00:01:03.000" in vtt


def test_a_webvtt_note_that_could_break_the_cue_list_is_refused():
    from app.services import subtitles as module

    with pytest.raises(SubtitleError) as refused:
        module._render(
            [Cue(start=0.0, end=1.0, text="x")],
            separator=".",
            header="WEBVTT\n\n",
            speakers=False,
            notes=("0.0 --> 1.0 is a guess",),
        )
    assert "-->" in str(refused.value)


def test_writing_out_no_cues_at_all_is_refused_rather_than_producing_an_empty_file():
    with pytest.raises(SubtitleError) as refused:
        to_srt([])
    assert "player" in str(refused.value)
