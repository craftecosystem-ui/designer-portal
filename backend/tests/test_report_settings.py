import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.services.report_templates import (
    apply_report_settings,
    template as get_template,
)

TEMPLATE_ID = "DETAILED_TECHNICAL"


def test_photographs_off_is_an_absolute_veto():
    shaped = apply_report_settings(get_template(TEMPLATE_ID), {"includePhotographs": False})
    assert not any(s.include_photos for s in shaped.sections)


def test_shaping_never_mutates_the_shared_template():
    base = get_template(TEMPLATE_ID)
    before = (base.number_headings, len(base.sections),
              tuple(s.photo_columns for s in base.sections))

    apply_report_settings(base, {
        "numberHeadings": False, "photoColumns": 4, "includeTableOfContents": False,
        "excludedStages": ["CLUSTER_CRAFT_BACKGROUND"],
    })

    after = (base.number_headings, len(base.sections),
             tuple(s.photo_columns for s in base.sections))
    assert before == after
    assert get_template(TEMPLATE_ID) is base


def test_asking_for_two_formats_is_refused_rather_than_half_served():
    import pytest
    from pydantic import ValidationError

    from app.schemas.design_workshops import ReportGenerateIn

    with pytest.raises(ValidationError) as raised:
        ReportGenerateIn(formats=["DOCX", "PDF"])
    assert "Choose one format at a time" in str(raised.value)

    assert ReportGenerateIn(formats=["PDF"]).formats == ["PDF"]
    assert ReportGenerateIn(formats=["docx"]).formats == ["DOCX"]
    assert ReportGenerateIn(formats=["DOCX", "docx"]).formats == ["DOCX"]
    assert ReportGenerateIn().formats == ["DOCX"], "the default is still one .docx"
