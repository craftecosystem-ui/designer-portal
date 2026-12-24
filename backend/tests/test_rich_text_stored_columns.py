from types import SimpleNamespace

from app.api.routes import data_browser
from app.services.rich_text import (
    BlockKind,
    Mark,
    RichBlock,
    RichDoc,
    RichSpan,
    from_stored_text,
    to_json,
    to_stored_text,
)

FORMATTED = RichDoc(blocks=(
    RichBlock(spans=(
        RichSpan("The warp is dressed with "),
        RichSpan("handspun", frozenset({Mark.BOLD})),
        RichSpan(" cotton."),
    )),
    RichBlock(kind=BlockKind.BULLET_ITEM, spans=(RichSpan("Dyed with indigo"),)),
    RichBlock(kind=BlockKind.BULLET_ITEM, spans=(RichSpan("Woven in Kutch"),)),
))

class TestStoredShape:
    def test_round_trip_through_the_column_preserves_the_marks(self):
        restored = from_stored_text(to_stored_text(FORMATTED))
        assert to_json(restored) == to_json(FORMATTED)
        assert Mark.BOLD in restored.blocks[0].spans[1].marks

def _interview(answer):
    return SimpleNamespace(
        responses=[
            SimpleNamespace(
                questionId="q1",
                answerText=answer,
                question=SimpleNamespace(prompt="How is the warp dressed?", sectionCode="A", sortOrder=1),
            )
        ]
    )


class TestInterviewAnswersTxt:
    def test_neither_spelling_of_the_envelope_reaches_the_file(self):
        body = data_browser._interview_answers(_interview(to_stored_text(FORMATTED)), {})
        assert '{"blocks"' not in body
        assert "{'blocks'" not in body
        assert "PARAGRAPH" not in body
        assert "BULLET_ITEM" not in body
