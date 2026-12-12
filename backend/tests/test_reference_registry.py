

import app.services.stage_definitions  # noqa: F401
from app.services.stage_schema import (
    validate_registry,
)


def test_the_registry_is_still_sound_with_the_cascades_declared():
    assert validate_registry() == []
