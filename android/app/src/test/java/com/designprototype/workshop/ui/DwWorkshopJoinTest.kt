package com.designprototype.workshop.ui

import org.junit.Assert.assertEquals
import org.junit.Test

class DwWorkshopJoinTest {

    private fun scan(
        workshopId: String = "cmsik2jg8000eh8xc1lcy661a",
        code: String = "DPW1:G:CMSIK2JG8000EH8XC1LCY661A:NEWD",
        deviceUtc: String = "2026-08-22T09:00:00Z",
        elapsed: Long = 1_000_000L,
        boot: Long = 1_700_000_000_000L,
        attempts: Int = 0,
    ) = DwPendingInduction(
        workshopId = workshopId,
        code = code,
        scannedAtDeviceUtc = deviceUtc,
        scannedAtElapsedMs = elapsed,
        bootWallClockMs = boot,
        attempts = attempts,
    )

    @Test
    fun `a scan for a different workshop is a second row`() {
        val one = scan(workshopId = "cmsik2jg8000eh8xc1lcy661a")
        val two = scan(workshopId = "cmsvfnb4y0001qq1bzd2g48lq")
        val merged = dwMergeInduction(listOf(one), two)
        assertEquals(2, merged.size)
        assertEquals(listOf(one.workshopId, two.workshopId), merged.map { it.workshopId })
    }
}
