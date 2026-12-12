package com.designprototype.workshop.ui

import com.designprototype.workshop.data.DwJoinCardDecode
import com.designprototype.workshop.data.decodeWorkshopJoinCard
import com.designprototype.workshop.data.formatWorkshopCodeForPrint
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DwJoinCardTest {

    private companion object {
        const val WORKSHOP_ID = "cmsik2jg8000eh8xc1lcy661a"

        const val CARD = "DPW2:J:CMSIK2JG8000EH8XC1LCY661A.9TQ4V0KZ7BXMHR3NDPJ2WY:7AWF"

        const val TAG = "DPW1:G:CMSIK2JG8000EH8XC1LCY661A:0PK3"
    }

    @Test
    fun `a join card is sixty characters and survives the printed form`() {
        assertEquals(60, CARD.length)
        val printed = formatWorkshopCodeForPrint(CARD)
        assertTrue("the printed form is grouped", printed.contains(" "))
        val decoded = decodeWorkshopJoinCard(printed)
        assertTrue(decoded is DwJoinCardDecode.Ok)
        assertEquals(CARD, (decoded as DwJoinCardDecode.Ok).code)
    }

    private fun queued(
        code: String = CARD,
        deviceUtc: String = "2026-08-20T06:30:00Z",
        elapsed: Long = 12_000L,
        boot: Long = 1_700_000_000_000L,
        bootId: String = "3f2504e0-4f89-11d3-9a0c-0305e82c3301",
    ) = DwPendingInduction(
        workshopId = WORKSHOP_ID,
        code = code,
        scannedAtDeviceUtc = deviceUtc,
        scannedAtElapsedMs = elapsed,
        bootWallClockMs = boot,
        kind = DW_INDUCTION_JOIN,
        bootId = bootId,
    )

    @Test
    fun `the evidence carries the monotonic pair in seconds and the boot it belongs to`() {
        val body = dwJoinCardEvidence(queued(), elapsedNowMs = 345_601_000L, clockJumped = false, sameBoot = true)

        assertEquals(CARD, body.code)
        assertEquals("2026-08-20T06:30:00Z", body.scannedAt)
        assertEquals(12L, body.scannedAtElapsedSec)
        assertEquals(345_601L, body.syncedAtElapsedSec)
        assertEquals("3f2504e0-4f89-11d3-9a0c-0305e82c3301", body.bootId)
        assertFalse(body.clockJumpObserved)
    }

    @Test
    fun `across a reboot the sync reading is omitted rather than made up`() {
        val body = dwJoinCardEvidence(queued(), elapsedNowMs = 60_000L, clockJumped = false, sameBoot = false)

        assertEquals("the scan's own reading is still evidence", 12L, body.scannedAtElapsedSec)
        assertNull("nothing may be subtracted across two boots", body.syncedAtElapsedSec)
    }

    @Test
    fun `an unknown device clock is sent as absent and not as a value`() {
        val body = dwJoinCardEvidence(
            queued(deviceUtc = "unknown"),
            elapsedNowMs = 20_000L,
            clockJumped = true,
            sameBoot = true,
        )
        assertNull(body.scannedAt)
        assertTrue("the flag is not an accusation, and it is still reported", body.clockJumpObserved)
    }

    @Test
    fun `a restart mints a new boot id and claims no clock jump`() {
        val before = DwBootMark("boot-one", lastElapsedMs = 900_000L, bootWallClockMs = 1_700_000_000_000L)
        val (after, jumped) = DwBootMark.advance(
            before,
            elapsedNowMs = 4_000L,
            wallNowMs = 1_700_000_004_000L,
            mint = { "boot-two" },
        )
        assertEquals("boot-two", after.bootId)
        assertEquals(4_000L, after.lastElapsedMs)
        assertFalse("a restart is not a clock change and must not be reported as one", jumped)
    }

    @Test
    fun `moving the date keeps the boot id and raises the flag`() {
        val before = DwBootMark("boot-one", lastElapsedMs = 900_000L, bootWallClockMs = 1_700_000_000_000L)
        val (after, jumped) = DwBootMark.advance(
            before,
            elapsedNowMs = 950_000L,
            wallNowMs = 1_700_000_000_000L + 950_000L - 172_800_000L,
            mint = { "boot-two" },
        )
        assertEquals("the boot has not changed", "boot-one", after.bootId)
        assertTrue(jumped)
        assertEquals(
            "the FIRST estimate of this boot is kept, so the flag stays true for the rest of it",
            1_700_000_000_000L,
            after.bootWallClockMs,
        )
    }

    @Test
    fun `an ask and a join card for the same workshop do not merge`() {
        val ask = DwPendingInduction(
            workshopId = WORKSHOP_ID,
            code = TAG,
            scannedAtDeviceUtc = "2026-08-20T06:00:00Z",
            scannedAtElapsedMs = 1_000L,
            bootWallClockMs = 1_700_000_000_000L,
            kind = DW_INDUCTION_ASK,
        )
        val merged = dwMergeInduction(listOf(ask), queued())

        assertEquals(2, merged.size)
        assertEquals(setOf(DW_INDUCTION_ASK, DW_INDUCTION_JOIN), merged.map { it.kind }.toSet())
    }

    @Test
    fun `a reprinted card replaces the one waiting and keeps the first scan time`() {
        val first = queued(elapsed = 1_000L, bootId = "boot-one")
        val reprint = queued(
            code = "DPW2:J:CMSIK2JG8000EH8XC1LCY661A.KKKKKKKKKKKKKKKKKKKKKK:XXXX",
            elapsed = 601_000L,
            bootId = "boot-one",
        )
        val merged = dwMergeInduction(listOf(first), reprint)

        assertEquals(1, merged.size)
        assertEquals("the card actually presented", reprint.code, merged.single().code)
        assertEquals("the FIRST scan's time survives", 1_000L, merged.single().scannedAtElapsedMs)
        assertEquals(
            "and the boot that reading belongs to survives with it",
            "boot-one",
            merged.single().bootId,
        )
    }
}
