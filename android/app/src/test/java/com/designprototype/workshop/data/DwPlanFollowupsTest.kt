package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class DwPlanFollowupsTest {
    @Test
    fun anAcceptedPushMovesTheMarksIntoACopiedStamp() {
        val settled = dwCopiesAfterPush(
            copiedFrom = mapOf("history" to "w0", "craftIntroduction" to "w1"),
            provenance = DwStageProvenanceDto(),
            sent = mapOf("history" to "w0", "craftIntroduction" to "w1"),
        )!!
        assertEquals(emptyMap<String, String>(), settled.first)
        assertEquals(DW_COPIED_SOURCE, settled.second.singleton["history"]?.source)
        assertEquals(setOf("history", "craftIntroduction"), dwPendingCopies(settled.first, settled.second.singleton, emptySet()))
    }

    @Test
    fun aBoxReCopiedDuringTheRoundTripKeepsItsNewerMark() {
        assertNull(dwCopiesAfterPush(mapOf("history" to "w9"), DwStageProvenanceDto(), mapOf("history" to "w0")))
    }

    @Test
    fun anExistingServerStampIsKept() {
        val stamp = DwFieldStampDto(by = "u1", at = "2026-10-17", source = DW_COPIED_SOURCE)
        val settled = dwCopiesAfterPush(
            mapOf("history" to "w0"),
            DwStageProvenanceDto(singleton = mapOf("history" to stamp)),
            mapOf("history" to "w0"),
        )!!
        assertEquals(stamp, settled.second.singleton["history"])
    }
}
