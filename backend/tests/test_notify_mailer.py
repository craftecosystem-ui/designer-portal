from __future__ import annotations

import pytest

from app.services import email_outbox, mailer, report_delivery


def test_the_office_link_is_a_secret_and_says_when_it_expires() -> None:
    params = {"workshopTitle": "Bagru prints", "officeName": "DC (H)", "expiresAt": "2026-10-25T06:30:00+00:00"}
    with pytest.raises(ValueError):
        mailer.render(mailer.REPORT_DELIVERY, params)
    rendered = mailer.render(mailer.REPORT_DELIVERY, params, secret="https://x.example/report-download?token=abc")
    assert "https://x.example/report-download?token=abc" in rendered.text
    assert "25 October 2026, 12:00 pm IST" in rendered.text
    assert mailer.REPORT_DELIVERY in mailer.EXPIRING_LINK_KINDS
    assert "token" not in mailer.subject_for(mailer.REPORT_DELIVERY, params)


def test_office_addresses_are_cleaned_and_refused_by_entry() -> None:
    kept, refused = report_delivery.clean_addresses(["A@Example.org; b@example.org", "a@example.org", "nope"])
    assert kept == ["a@example.org", "b@example.org"] and refused == ["nope"]


def test_an_address_longer_than_smtp_allows_is_refused_without_a_slow_match() -> None:
    long_address = "a@" + "b." * 2000 + "!"
    kept, refused = report_delivery.clean_addresses([long_address, "x@" + "y" * 250 + ".org"])
    assert kept == [] and refused == [long_address, "x@" + "y" * 250 + ".org"]


def test_each_preference_governs_its_own_kinds() -> None:
    assert email_outbox.PREFERENCE_FOR_KIND[mailer.REPORT_APPROVED] == "emailWorkshopUpdates"
    assert email_outbox.PREFERENCE_FOR_KIND[mailer.RECORD_COMMENT] == "emailAccessNotices"
    assert mailer.REPORT_DELIVERY not in email_outbox.PREFERENCE_FOR_KIND, "the office's copy is not a notice"
    assert mailer.PASSWORD_LINK not in email_outbox.PREFERENCE_FOR_KIND
