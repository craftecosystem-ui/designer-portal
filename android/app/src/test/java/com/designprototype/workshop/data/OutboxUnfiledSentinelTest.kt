package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class OutboxUnfiledSentinelTest {

    @Test
    fun `a box with something in it has no absence to explain`() {
        assertNull(unfiledLinkReason(selectedId = "dw_9", baselineId = "dw_9", hadOptions = true))
        assertNull(unfiledLinkReason(selectedId = "dw_9", baselineId = "", hadOptions = false))
        assertNull(unfiledLinkReason(selectedId = "dw_9", baselineId = "dw_1", hadOptions = false))
    }

    @Test
    fun `only the chosen absence becomes a clearance on the replay`() {
        val chosen = pending(
            workshopUnfiledReasons(
                designWorkshop = unfiledLinkReason(selectedId = "", baselineId = "dw_9", hadOptions = false),
            )
        )
        val nothingOnOffer = pending(
            workshopUnfiledReasons(
                designWorkshop = unfiledLinkReason(selectedId = "", baselineId = "", hadOptions = false),
            )
        )

        assertEquals(setOf("designWorkshopId"), chosen.clearedLinkKeys)
        assertEquals(emptySet<String>(), chosen.emptyPickerKeys)
        assertEquals(emptySet<String>(), nothingOnOffer.clearedLinkKeys)
        assertEquals(setOf("designWorkshopId"), nothingOnOffer.emptyPickerKeys)
    }

    @Test
    fun `a form that mounts one picker cannot unfile the column it never showed anybody`() {
        val one = workshopUnfiledReasons(designWorkshop = UNFILED_BY_CHOICE)
        assertEquals(mapOf("designWorkshopId" to UNFILED_BY_CHOICE), one)
        assertEquals(setOf("designWorkshopId"), pending(one).clearedLinkKeys)

        assertEquals(emptyMap<String, String>(), workshopUnfiledReasons())
        assertEquals(emptySet<String>(), pending(workshopUnfiledReasons()).clearedLinkKeys)
    }

    private fun pending(unfiled: Map<String, String>) = PendingEntry(
        id = "entry-1",
        type = "artisan",
        payloadJson = "{\"name\":\"Giriraj Prasad\"}",
        label = "Giriraj Prasad",
        createdAt = "2026-08-30T10:00:00Z",
        targetId = "ar_1",
        unfiled = unfiled,
    )
}
