package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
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

    @Test
    fun `nothing remaining means the next press is the one refused`() {
        assertTrue(dwAiVerbCapView(stored(remaining = 0), designer, today).spent)
        assertTrue(dwAiVerbCapView(stored(remaining = -4), designer, today).spent)
        assertFalse(dwAiVerbCapView(stored(remaining = 1), designer, today).spent)
    }

    @Test
    fun `a run's own answer is what the mirror learns from`() {
        val dto = DwAiVerbResultDto(
            aiVerbsLimit = 25,
            aiVerbsUsed = 22,
            aiVerbsRemaining = 3,
            aiVerbDay = today,
            aiVerbsByVerb = mapOf("PROOFREAD" to 12, "CAPTION" to 10),
        )
        val learned = dwAiVerbAllowanceOf(dto, designer)!!
        assertEquals(designer, learned.userId)
        assertEquals(today, learned.day)
        assertEquals(25, learned.limit)
        assertEquals(3, learned.remaining)
        assertEquals(mapOf("PROOFREAD" to 12, "CAPTION" to 10), learned.byVerb)

        val view = dwAiVerbCapView(learned, designer, today)
        assertFalse(view.spent)
        assertEquals(DW_AI_VERB_COUNTDOWN_FROM, view.remaining)
    }

    @Test
    fun `only the refusal that says when to try again is treated as transient`() {
        val cap = DwAiVerbCapRefused(detail = "You have used all 25 of today's runs.", retryAfterSeconds = null)
        assertFalse(cap.transientThrottle)

        val throttle = DwAiVerbCapRefused(detail = "Too many requests.", retryAfterSeconds = 3)
        assertTrue(throttle.transientThrottle)
    }
}
