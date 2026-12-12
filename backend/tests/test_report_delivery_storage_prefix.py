from __future__ import annotations

from app.services import report_delivery


def test_storage_key_is_under_the_granted_private_prefix() -> None:
    key = report_delivery.storage_key_for("wk123", "Report — Barpali.pdf")
    assert key.startswith("report-deliveries/wk123/")
    assert not key.startswith("media/")
