import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.services.report_builder import WorkshopData, build_report
from app.services.report_model import (
    HeadingBlock,
    ImageRef,
    ParagraphBlock,
    ReportMeta,
    TableBlock,
    runs_text,
)
from app.services.report_questionnaires import (
    MAX_SITTINGS_PER_QUESTIONNAIRE,
    NOT_RECORDED,
    RETIRED_NOTE,
    QuestionnaireAnswer,
    QuestionnaireItem,
    QuestionnaireSitting,
    attach_questionnaires,
    questionnaire_annexure_blocks,
    questionnaires_of,
)
from app.services.rich_text import Mark, RichBlock, RichDoc, RichSpan, to_stored_text


def _meta() -> ReportMeta:
    return ReportMeta(title="Workshop", subtitle="Cluster",
                      generated_at="2026-08-08T00:00:00Z")


def _resolver(media_id: str) -> ImageRef:
    return ImageRef(source=media_id, width_px=800, height_px=600, mime_type="image/jpeg")


def _answer(prompt: str, text: str = "", **kw) -> QuestionnaireAnswer:
    base = {"section_code": "A", "section_title": "Household"}
    base.update(kw)
    return QuestionnaireAnswer(prompt=prompt, answer_text=text, **base)


def _sitting(name: str = "Ramesh Meher", answers=(), **kw) -> QuestionnaireSitting:
    base = {"entry_id": "entry-1", "title": "Sitting 1", "source": "APP",
            "recorded_at": "2026-02-11T09:30:00+00:00", "recorded_by": "A Designer"}
    base.update(kw)
    return QuestionnaireSitting(respondent_name=name, answers=tuple(answers), **base)


def _item(sittings=(), **kw) -> QuestionnaireItem:
    base = {"questionnaire_id": "cq-1", "title": "Loom and livelihood survey",
            "version": 3, "question_count": 2, "source_filename": "loom-survey.xlsx"}
    base.update(kw)
    return QuestionnaireItem(sittings=tuple(sittings), **base)


def _filled() -> QuestionnaireItem:
    return _item([
        _sitting(answers=[
            _answer("How many looms do you own?", "12"),
            _answer("Who else weaves in the household?", "My wife and my elder son"),
        ]),
    ])


def _document(items, template_id: str = "DCH_STANDARD"):
    data = WorkshopData(workshop_id="w1", title="Workshop")
    if items is not None:
        attach_questionnaires(data, items)
    document, warnings = build_report(data, template_id, _resolver, meta=_meta())
    return document, warnings


def _text(document) -> str:
    out: list[str] = []
    for block in document.blocks:
        if isinstance(block, (HeadingBlock, ParagraphBlock)):
            out.append(runs_text(block.runs))
        elif isinstance(block, TableBlock):
            out.extend(runs_text(c) for row in block.rows for c in row)
            out.extend(col.header for col in block.columns)
            out.append(block.caption)
    return "\n".join(out)


def test_the_answers_reach_a_generated_report():
    document, _warnings = _document([_filled()])
    text = _text(document)
    assert "Annexure — Questionnaire responses" in text
    assert "Loom and livelihood survey" in text
    assert "Ramesh Meher" in text
    assert "How many looms do you own?" in text
    assert "12" in text
    assert "My wife and my elder son" in text


def test_attach_and_read_round_trip_on_the_real_workshop_data():
    data = WorkshopData(workshop_id="w1", title="Workshop")
    assert questionnaires_of(data) == ()
    attach_questionnaires(data, [_filled()])
    assert len(questionnaires_of(data)) == 1
    assert questionnaires_of(data)[0].questionnaire_id == "cq-1"


def test_a_reworded_question_prints_under_the_wording_its_answer_was_given_under():
    item = _item([
        _sitting(answers=[
            _answer("How many looms do you own?", "12", is_retired=True),
        ]),
    ])
    text = _text(_document([item])[0])
    assert "How many looms do you own?" in text
    assert RETIRED_NOTE in text


def test_a_required_question_left_blank_prints_as_a_visible_gap():
    item = _item([
        _sitting(answers=[
            _answer("How many looms do you own?", "12"),
            _answer("What is your monthly income?", "", is_required=True),
            _answer("Any other trade?", ""),
        ]),
    ])
    text = _text(_document([item])[0])
    assert NOT_RECORDED in text
    assert "What is your monthly income?" in text
    assert "Any other trade?" not in text, (
        "an unanswered optional question printed a row, which turns an eight-answer sitting into a "
        "forty-row table of blanks"
    )


def test_too_many_sittings_are_capped_and_counted_rather_than_dropped():
    sittings = [
        _sitting(f"Respondent {i}", entry_id=f"entry-{i}",
                 answers=[_answer("How many looms do you own?", str(i))])
        for i in range(MAX_SITTINGS_PER_QUESTIONNAIRE + 4)
    ]
    text = _text(_document([_item(sittings)])[0])
    assert "4 further sittings were recorded" in text
    assert f"Respondent {MAX_SITTINGS_PER_QUESTIONNAIRE - 1}" in text
    assert f"Respondent {MAX_SITTINGS_PER_QUESTIONNAIRE + 1}" not in text


class _Doc:
    def __init__(self, blocks) -> None:
        self.blocks = blocks


def _all_text(blocks) -> str:
    return _text(_Doc(blocks))


def _stored(*paragraphs: str) -> str:
    return to_stored_text(
        RichDoc(
            blocks=tuple(
                RichBlock(spans=(RichSpan(text, marks=frozenset({Mark.BOLD})),))
                for text in paragraphs
            )
        )
    )


class TestRichTextAnswers:
    def test_and_never_prints_the_documents_own_json(self):
        item = _item(sittings=[_sitting(answers=[_answer("How many looms?", _stored("Twelve looms"))])])
        text = _all_text(questionnaire_annexure_blocks([item]))
        assert "{'blocks'" not in text
        assert '{"blocks"' not in text
        assert "PARAGRAPH" not in text
