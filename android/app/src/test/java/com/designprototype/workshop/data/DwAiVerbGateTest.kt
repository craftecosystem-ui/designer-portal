package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertSame
import org.junit.Test

class DwAiVerbGateTest {

    private fun conditions(
        draftRead: Boolean = true,
        workshopOnServer: Boolean = true,
        consent: DwTier3Consent = DwTier3Consent.GRANTED,
        online: Boolean = true,
        capSpent: Boolean = false,
        capRefusal: String? = null,
    ) = DwVerbConditions(
        draftRead = draftRead,
        workshopOnServer = workshopOnServer,
        consent = consent,
        online = online,
        capSpent = capSpent,
        capRefusal = capRefusal,
    )

    private fun sentence(gate: DwVerbGate): String =
        (gate as DwVerbGate.Refused).sentence

    @Test
    fun `a synced workshop with a granted consent, a connection and room is ready`() {
        assertSame(DwVerbGate.Ready, dwVerbGate(conditions()))
    }

    @Test
    fun `nothing is claimed about a workshop whose draft has not been read`() {
        assertSame(
            DwVerbGate.StillReading,
            dwVerbGate(conditions(draftRead = false, consent = DwTier3Consent.NOT_RECORDED)),
        )
        assertSame(
            DwVerbGate.StillReading,
            dwVerbGate(conditions(draftRead = false, workshopOnServer = false, online = false)),
        )
    }

    @Test
    fun `no answer on record is consent and only a refusal stops a verb`() {
        assertSame(DwVerbGate.Ready, dwVerbGate(conditions(consent = DwTier3Consent.NOT_RECORDED)))
        val refused = sentence(dwVerbGate(conditions(consent = DwTier3Consent.REFUSED)))
        assertEquals("The artisan declined sharing, so AI tools are off.", refused)
        assertEquals("Change consent", DW_VERB_CONSENT_LINK_LABEL)
    }
}
