package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DwReportApprovalTest {

    private val json = Json {
        ignoreUnknownKeys = true
        explicitNulls = false
        isLenient = true
        coerceInputValues = true
    }

    @Test
    fun `a list row carrying the sign-off decodes every key`() {
        val row = json.decodeFromString(
            DesignWorkshopDto.serializer(),
            """
            {"id":"dw_1","status":"SUBMITTED","approvedAt":"2026-10-09T10:15:00+00:00",
             "approvedById":"u_min","approvedRound":3,"handedOnAt":"2026-10-10T08:00:00+00:00",
             "handedOnTo":"Office of the Development Commissioner (Handicrafts)",
             "handedOnById":"u_master","handedOnExportId":"exp_1","lastHandedInAt":"2026-10-08T09:00:00+00:00"}
            """.trimIndent(),
        )
        assertEquals("2026-10-09T10:15:00+00:00", row.approvedAt)
        assertEquals("u_min", row.approvedById)
        assertEquals(3, row.approvedRound)
        assertEquals("2026-10-10T08:00:00+00:00", row.handedOnAt)
        assertEquals("Office of the Development Commissioner (Handicrafts)", row.handedOnTo)
    }

    @Test
    fun `an approved report and a handed-on one are frozen, and nothing else is`() {
        assertTrue(dwIsFrozen("APPROVED", null))
        assertTrue(dwIsFrozen("SUBMITTED", "2026-10-10T08:00:00+00:00"))
        assertFalse(dwIsFrozen("SUBMITTED", null))
        assertFalse(dwIsFrozen("SUBMITTED", ""))
        for (open in listOf("DRAFT", "IN_PROGRESS", "COMPLETE", "PRE_SUBMISSION", "NEEDS_REVISION", "ARCHIVED")) {
            assertFalse("$open must not be frozen", dwIsFrozen(open, null))
        }
        assertFalse(dwIsFrozen("SOME_FUTURE_STATE", "2026-10-10T08:00:00+00:00"))
        assertTrue(dwIsFrozen(" approved ", null))
    }

    @Test
    fun `the memo keeps what the single read said, and a reopened report clears it`() {
        val id = "dw_memo_${System.nanoTime()}"
        DwReportFreeze.rememberRead(
            id,
            DesignWorkshopDetailDto(
                id = id, status = "APPROVED", approvedAt = "2026-10-09T10:15:00+00:00",
                approvedByName = "Ritu Menon", approvedByRole = "MINISTRY_ADMIN",
            ),
        )
        assertEquals(DW_FROZEN_APPROVED_SENTENCE, DwReportFreeze.sentenceFor(id))
        assertEquals("Ritu Menon", DwReportFreeze.signOffFor(id)?.approvedByName)

        DwReportFreeze.rememberRead(id, DesignWorkshopDetailDto(id = id, status = "NEEDS_REVISION"))
        assertNull(DwReportFreeze.sentenceFor(id))
        assertNull(DwReportFreeze.signOffFor(id))
    }
}
