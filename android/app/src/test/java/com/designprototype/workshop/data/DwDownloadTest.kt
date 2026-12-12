package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DwDownloadTest {

    @Test
    fun theResumePlanRefusesEveryPrefixItCannotReasonAbout() {
        val total = 292_571_207L

        assertEquals(DwResumeDecision.START_FRESH, dwResumePlan(0L, total, true))
        assertEquals(DwResumeDecision.START_FRESH, dwResumePlan(0L, total, false))
        assertEquals(
            DwResumeDecision.RESUME_FROM_PARTIAL,
            dwResumePlan(200_000_000L, total, true),
        )
        assertEquals(
            "A host that will not honour a range cannot be resumed from.",
            DwResumeDecision.DISCARD_AND_RESTART,
            dwResumePlan(200_000_000L, total, false),
        )
        assertEquals(
            "A prefix at the pinned length has nothing to resume to.",
            DwResumeDecision.DISCARD_AND_RESTART,
            dwResumePlan(total, total, true),
        )
        assertEquals(
            "Past the pinned length is not a prefix of anything.",
            DwResumeDecision.DISCARD_AND_RESTART,
            dwResumePlan(total + 1L, total, true),
        )
        assertEquals(
            "With no length there is no telling a prefix from a whole file.",
            DwResumeDecision.DISCARD_AND_RESTART,
            dwResumePlan(200_000_000L, null, true),
        )
    }

    @Test
    fun onlyATwoOhSixThatStartsWhereWeAskedIsAResume() {
        assertTrue(dwRangeHonoured(206, 200_000_000L, 200_000_000L))
        assertFalse("200 is the whole file again.", dwRangeHonoured(200, null, 200_000_000L))
        assertFalse(
            "A 206 starting somewhere else would stitch the wrong bytes together.",
            dwRangeHonoured(206, 0L, 200_000_000L),
        )
        assertFalse(dwRangeHonoured(206, null, 200_000_000L))
        assertFalse(dwRangeHonoured(416, 0L, 200_000_000L))
    }
}
