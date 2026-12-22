CONSENT_DOCUMENT = "docs/DECISION-usage-consent-at-sign-in.md"

PRIOR_CONSENT_DOCUMENT: str | None = "docs/DECISION-usage-consent-default.md"

METHODOLOGY_DOCUMENT = "docs/METHODOLOGY-usage-instrumentation.md"

RECORDING_HISTORY: tuple[str, ...] = (
    "Recording started on 30 August 2026. There is nothing from before then.",
    "Entries recorded before 30 August 2026 are marked as unanswered, because nobody had been "
    "asked yet. Figures that span that date mix the two.",
    "Until 22 December 2026, accounts that had not answered were recorded without a name. Since "
    "then they count as agreeing and are recorded with their name, marked as not asked yet.",
)
