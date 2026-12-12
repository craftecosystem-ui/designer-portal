
import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.services.report_custom_sections import (
    CustomReportField,
)
from app.services.stage_schema import Tier


def test_the_default_is_basic_so_a_caller_that_supplies_no_tier_loses_nothing():
    assert CustomReportField(key="k", label="L").tier == "BASIC"
    assert CustomReportField(key="k", label="L").within(Tier.BASIC.rank) is True
