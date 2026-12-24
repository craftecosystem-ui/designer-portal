package com.designprototype.workshop.ui

import com.designprototype.workshop.data.TwoFactorStatusDto
import kotlinx.serialization.json.Json
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class TwoStepSwitchTest {
    private val pending = TwoFactorStatusDto(enabled = false, pending = true)

    @Test
    fun anUnfinishedSetupReadsOffNeverOn() {
        val view = TwoStepSwitch.view(pending, TwoStepSwitch.Phase.IDLE)
        assertFalse(view.checked)
        assertTrue(view.statusLine.startsWith("Off · You started setting this up and did not finish"))
    }

    @Test
    fun theStatusWireCarriesPendingAndAnOlderServerReadsAsNotPending() {
        val json = Json { ignoreUnknownKeys = true }
        assertTrue(json.decodeFromString<TwoFactorStatusDto>("""{"enabled":false,"pending":true,"recovery_codes_remaining":0,"enabled_at":null}""").pending)
        assertFalse(json.decodeFromString<TwoFactorStatusDto>("""{"enabled":false,"recovery_codes_remaining":0,"enabled_at":null}""").pending)
    }
}
