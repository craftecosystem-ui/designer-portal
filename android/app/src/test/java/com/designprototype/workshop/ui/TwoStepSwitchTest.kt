package com.designprototype.workshop.ui

import com.designprototype.workshop.data.TwoFactorStatusDto
import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class TwoStepSwitchTest {
    private val off = TwoFactorStatusDto(enabled = false, pending = false)
    private val pending = TwoFactorStatusDto(enabled = false, pending = true)

    @Test
    fun settingUpIsNotOn() {
        val view = TwoStepSwitch.view(off, TwoStepSwitch.Phase.SETUP)
        assertFalse(view.checked)
        assertTrue(view.statusLine.startsWith("Setting up…"))
    }

    @Test
    fun anUnfinishedSetupReadsOffNeverOn() {
        val view = TwoStepSwitch.view(pending, TwoStepSwitch.Phase.IDLE)
        assertFalse(view.checked)
        assertTrue(view.statusLine.startsWith("Off · You started setting this up and did not finish"))
    }

    @Test
    fun backgroundingForTheAuthenticatorDoesNotDiscardButLeavingDoes() {
        assertTrue(TwoStepSwitch.leavingDiscards(TwoStepSwitch.Leave.CANCEL))
        assertTrue(TwoStepSwitch.leavingDiscards(TwoStepSwitch.Leave.SWITCH_OFF))
        assertTrue(TwoStepSwitch.leavingDiscards(TwoStepSwitch.Leave.SCREEN_CLOSED))
        assertFalse(TwoStepSwitch.leavingDiscards(TwoStepSwitch.Leave.BACKGROUNDED))
        assertFalse(TwoStepSwitch.leavingDiscards(TwoStepSwitch.Leave.BACKGROUNDED, 60_000L))
        assertFalse(TwoStepSwitch.leavingDiscards(TwoStepSwitch.Leave.BACKGROUNDED, TwoStepSwitch.AWAY_LIMIT_MILLIS))
        assertTrue(TwoStepSwitch.leavingDiscards(TwoStepSwitch.Leave.BACKGROUNDED, TwoStepSwitch.AWAY_LIMIT_MILLIS + 1))
        assertEquals(5L * 60L * 1000L, TwoStepSwitch.AWAY_LIMIT_MILLIS)
    }

    @Test
    fun theStatusWireCarriesPendingAndAnOlderServerReadsAsNotPending() {
        val json = Json { ignoreUnknownKeys = true }
        assertTrue(json.decodeFromString<TwoFactorStatusDto>("""{"enabled":false,"pending":true,"recovery_codes_remaining":0,"enabled_at":null}""").pending)
        assertFalse(json.decodeFromString<TwoFactorStatusDto>("""{"enabled":false,"recovery_codes_remaining":0,"enabled_at":null}""").pending)
    }
}
