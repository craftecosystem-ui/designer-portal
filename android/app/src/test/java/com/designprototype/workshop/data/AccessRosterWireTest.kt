package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonNull
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class AccessRosterWireTest {

    private val json = Json { ignoreUnknownKeys = true; explicitNulls = false }

    @Test
    fun `an emptied box sends an explicit null so the column is actually cleared`() {
        val body = accessRosterUpdateJson(fullName = "", role = null, notes = "   ")
        assertEquals(JsonNull, body["fullName"])
        assertEquals(JsonNull, body["role"])
        assertEquals(JsonNull, body["notes"])
    }

    @Test
    fun `the correction body can never move the gate`() {
        val body = accessRosterUpdateJson(fullName = "Asha", role = "DESIGNER", notes = "note")
        assertEquals(
            "the PATCH may write these three admin-typed columns and nothing else",
            setOf("fullName", "role", "notes"),
            body.keys
        )
        assertFalse("an email key here would let a name edit re-point somebody's access", body.containsKey("email"))
        assertFalse("status moves through the decision endpoint, which stamps who decided", body.containsKey("status"))
    }

    @Test
    fun `the decision body carries the decision, and the role only when one was chosen`() {
        val plain = json.encodeToString(AccessDecisionBody.serializer(), AccessDecisionBody(decision = AccessDecision.APPROVE))
        assertTrue(plain.contains("\"decision\":\"APPROVE\""))
        assertFalse(plain.contains("role"))

        val tiered = json.encodeToString(
            AccessDecisionBody.serializer(),
            AccessDecisionBody(decision = AccessDecision.APPROVE, role = "RESEARCHER")
        )
        assertTrue(tiered.contains("\"role\":\"RESEARCHER\""))
    }
}
