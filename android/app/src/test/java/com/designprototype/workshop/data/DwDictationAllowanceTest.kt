package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DwDictationAllowanceTest {

    private val designer = "usr_meera"
    private val colleague = "usr_ravi"

    @Test
    fun `the day turns at midnight India time and not at midnight UTC`() {
        val lastSecond = java.time.Instant.parse("2026-08-12T18:29:59Z").toEpochMilli()
        assertEquals("2026-08-12", dwDictationIstDay(lastSecond))

        val firstSecond = java.time.Instant.parse("2026-08-12T18:30:00Z").toEpochMilli()
        assertEquals("2026-08-13", dwDictationIstDay(firstSecond))

        val utcMidnight = java.time.Instant.parse("2026-08-13T00:00:00Z").toEpochMilli()
        assertEquals("2026-08-13", dwDictationIstDay(utcMidnight))
    }

    @Test
    fun `one designer's spent day does not refuse their colleague`() {
        val spent = DwDictationAllowance(designer, "2026-08-12", limit = 40, remaining = 0)
        assertTrue(dwDictationCapView(spent, designer, "2026-08-12").spent)
        val theirs = dwDictationCapView(spent, colleague, "2026-08-12")
        assertFalse("A different account has a different allowance", theirs.spent)
        assertNull("And must not be shown somebody else's ceiling", theirs.limit)
    }
}
