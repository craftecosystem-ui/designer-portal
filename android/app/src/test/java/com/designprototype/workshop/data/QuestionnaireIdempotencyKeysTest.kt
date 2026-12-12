package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class QuestionnaireIdempotencyKeysTest {

    private val serverRule = Regex("^[A-Za-z0-9_-]{8,128}$")

    @Test
    fun `adoption keys are stable per step and valid for the server`() {
        val first = adoptionIdempotencyKey("rq_1.dpwq", "s0", "q3")
        assertEquals(first, adoptionIdempotencyKey("rq_1.dpwq", "s0", "q3"))
        assertTrue(first != adoptionIdempotencyKey("rq_1.dpwq", "s0", "q4"))
        assertTrue(first, serverRule.matches(first))
        assertTrue(serverRule.matches(adoptionIdempotencyKey("", "q")))
        assertTrue(serverRule.matches(adoptionIdempotencyKey("x".repeat(300), "q")))
        assertTrue(serverRule.matches(adoptionIdempotencyKey("कारीगर", "q")))
    }
}
