package com.designprototype.workshop.data

import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DwAiVerbAllowanceTest {

    private val designer = "usr_meera"
    private val colleague = "usr_ravi"
    private val today = "2026-08-19"
    private val yesterday = "2026-08-18"

    private fun stored(
        userId: String = designer,
        day: String = today,
        limit: Int? = 25,
        remaining: Int? = 3,
        byVerb: Map<String, Int> = mapOf("PROOFREAD" to 12, "CAPTION" to 10),
    ) = DwAiVerbAllowance(
        userId = userId,
        day = day,
        limit = limit,
        remaining = remaining,
        byVerb = byVerb,
    )

    @Test
    fun `one designer's spent day says nothing about the next designer's`() {
        val spent = stored(userId = designer, remaining = 0)
        assertTrue(dwAiVerbCapView(spent, designer, today).spent)

        val forTheColleague = dwAiVerbCapView(spent, colleague, today)
        assertFalse(forTheColleague.spent)
        assertNull(forTheColleague.limit)
    }

    @Test
    fun `yesterday's refusal does not refuse today`() {
        val view = dwAiVerbCapView(stored(day = yesterday, remaining = 0), designer, today)
        assertFalse(view.spent)
        assertNull(view.limit)
        assertNull(view.remaining)
    }
}
