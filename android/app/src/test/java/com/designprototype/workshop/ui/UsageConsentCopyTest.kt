package com.designprototype.workshop.ui

import com.designprototype.workshop.data.USAGE_CONSENT_GRANTED
import com.designprototype.workshop.data.USAGE_CONSENT_NOT_RECORDED
import com.designprototype.workshop.data.USAGE_CONSENT_REFUSED
import com.designprototype.workshop.data.UsageConsentGateDto
import com.designprototype.workshop.data.UserDto
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class UsageConsentCopyTest {

    @Test
    fun `blocking reads the server's boolean and nothing else`() {
        val account = UserDto(id = "u1", email = "a@b.c", name = "A", role = "DESIGNER")
        assertFalse(usageConsentBlocks(account))
        assertFalse(usageConsentBlocks(null))

        assertTrue(
            usageConsentBlocks(
                account.copy(usageConsentGate = UsageConsentGateDto(state = USAGE_CONSENT_NOT_RECORDED, required = true))
            )
        )
        assertFalse(
            usageConsentBlocks(
                account.copy(usageConsentGate = UsageConsentGateDto(state = USAGE_CONSENT_REFUSED, required = false))
            )
        )
        assertTrue(
            usageConsentBlocks(
                account.copy(
                    usageConsentGate = UsageConsentGateDto(
                        state = USAGE_CONSENT_GRANTED,
                        required = true,
                        noticeVersion = "2026-09-01.1",
                        agreedVersion = "2026-08-30.1",
                    )
                )
            )
        )
    }

    @Test
    fun `an answer this build cannot read falls to never-asked and never to granted`() {
        assertEquals(
            usageConsentHeading(USAGE_CONSENT_NOT_RECORDED),
            usageConsentHeading("WITHDRAWN_PENDING_REVIEW")
        )
    }
}
