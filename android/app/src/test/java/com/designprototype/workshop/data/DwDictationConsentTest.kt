package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Test

class DwDictationConsentTest {

    private val theThird = "2026-08-03T10:15:00.000Z"
    private val theFifth = "2026-08-05T09:00:00.000Z"

    private fun granted(recordedAt: String? = theThird, synced: Boolean = false) = DraftConsent(
        decision = DW_CONSENT_GRANTED,
        recordedAt = recordedAt,
        recordedById = "usr_meera",
        recordedByName = "Meera Joshi",
        synced = synced,
    )

    private fun refused(recordedAt: String? = theThird, synced: Boolean = false) =
        granted(recordedAt, synced).copy(decision = DW_CONSENT_REFUSED)

    @Test
    fun `only the three tokens are readable and everything else gates`() {
        assertEquals(DwTier3Consent.GRANTED, dwTier3ConsentOf(DW_CONSENT_GRANTED))
        assertEquals(DwTier3Consent.REFUSED, dwTier3ConsentOf(DW_CONSENT_REFUSED))
        assertEquals(DwTier3Consent.NOT_RECORDED, dwTier3ConsentOf(DW_CONSENT_NOT_RECORDED))
        listOf(null, "", "   ", "granted", " GRANTED ", "GRANTED_WITH_NOTE", "yes", "true", "1")
            .forEach { token ->
                assertEquals(
                    "Only an exact GRANTED may open the rung: $token",
                    DwTier3Consent.NOT_RECORDED,
                    dwTier3ConsentOf(token),
                )
            }
        DwTier3Consent.values().forEach { consent ->
            assertEquals(consent, dwTier3ConsentOf(dwTier3ConsentToken(consent)))
        }
    }

    @Test
    fun `a withdrawal on the server beats an older grant this phone never sent`() {
        assertEquals(
            DwConsentMerge.TAKE_SERVER,
            dwConsentMerge(
                onDevice = granted(recordedAt = theThird),
                serverDecision = DW_CONSENT_REFUSED,
                serverRecordedAt = theFifth,
                serverKnown = true,
            ),
        )
    }

    @Test
    fun `an answer recorded here later than the server's is the one that is pushed`() {
        assertEquals(
            DwConsentMerge.PUSH_DEVICE,
            dwConsentMerge(
                onDevice = granted(recordedAt = theFifth),
                serverDecision = DW_CONSENT_REFUSED,
                serverRecordedAt = theThird,
                serverKnown = true,
            ),
        )
        assertEquals(
            DwConsentMerge.PUSH_DEVICE,
            dwConsentMerge(
                onDevice = refused(recordedAt = theFifth),
                serverDecision = DW_CONSENT_GRANTED,
                serverRecordedAt = theThird,
                serverKnown = true,
            ),
        )
    }

    @Test
    fun `an unorderable pair resolves to the refusal`() {
        listOf(null, "", "not a date", "2026-08-03").forEach { unusable ->
            assertEquals(
                "A grant that cannot be shown to be newer must not beat a refusal: $unusable",
                DwConsentMerge.TAKE_SERVER,
                dwConsentMerge(
                    onDevice = granted(recordedAt = unusable),
                    serverDecision = DW_CONSENT_REFUSED,
                    serverRecordedAt = theFifth,
                    serverKnown = true,
                ),
            )
            assertEquals(
                DwConsentMerge.PUSH_DEVICE,
                dwConsentMerge(
                    onDevice = refused(recordedAt = unusable),
                    serverDecision = DW_CONSENT_GRANTED,
                    serverRecordedAt = theFifth,
                    serverKnown = true,
                ),
            )
        }
    }

    @Test
    fun `an unreachable server leaves the answer here alone`() {
        assertEquals(
            DwConsentMerge.PUSH_DEVICE,
            dwConsentMerge(granted(), serverDecision = null, serverRecordedAt = null, serverKnown = false),
        )
        assertEquals(
            DwConsentMerge.KEEP_DEVICE,
            dwConsentMerge(
                onDevice = granted(synced = true),
                serverDecision = null,
                serverRecordedAt = null,
                serverKnown = false,
            ),
        )
        assertEquals(
            "Nothing recorded and nothing read is nothing to do",
            DwConsentMerge.KEEP_DEVICE,
            dwConsentMerge(DraftConsent(), serverDecision = null, serverRecordedAt = null, serverKnown = false),
        )
    }

    @Test
    fun `a synced answer yields to the server`() {
        assertEquals(
            DwConsentMerge.TAKE_SERVER,
            dwConsentMerge(granted(synced = true), DW_CONSENT_REFUSED, theFifth, serverKnown = true),
        )
        assertEquals(
            DwConsentMerge.TAKE_SERVER,
            dwConsentMerge(granted(synced = true), DW_CONSENT_NOT_RECORDED, null, serverKnown = true),
        )
        assertEquals(
            DwConsentMerge.TAKE_SERVER,
            dwConsentMerge(DraftConsent(), DW_CONSENT_GRANTED, theThird, serverKnown = true),
        )
    }
}
