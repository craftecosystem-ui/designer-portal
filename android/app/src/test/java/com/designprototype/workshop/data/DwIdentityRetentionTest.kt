package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DwIdentityRetentionTest {

    private val json = Json {
        ignoreUnknownKeys = true
        explicitNulls = false
        isLenient = true
        coerceInputValues = true
    }

    @Test
    fun `every unrecognised value resolves to discard rather than raising`() {
        listOf(null, "", "   ", "keep", "KEEP", "true", "1", "yes", "None", "delete", "STORED", "st ore")
            .forEach { raw ->
                assertEquals(
                    "“$raw” must not be able to retain an identity document",
                    DW_RETENTION_DISCARD,
                    parseRetention(raw),
                )
            }
    }

    @Test
    fun `only an explicit stored-false counts as the server having promised anything`() {
        val explicit = json.decodeFromString(
            DwIdentityOcrDto.serializer(),
            """{"aadhaarCandidates":[],"pehchanCandidates":[],"rejectedAadhaarCount":0,
                "provider":"openai","requiresConfirmation":true,
                "photograph":{"stored":false,"retention":"DISCARD",
                              "decisionRoute":"/design-workshops/ocr/identity/retention"}}"""
        )
        assertTrue(photographWasNotStored(explicit))
        assertEquals("DISCARD", explicit.photograph?.retention)
        assertEquals("/design-workshops/ocr/identity/retention", explicit.photograph?.decisionRoute)

        val olderDeployment = json.decodeFromString(
            DwIdentityOcrDto.serializer(),
            """{"aadhaarCandidates":[],"pehchanCandidates":[],"rejectedAadhaarCount":0,
                "provider":"openai","requiresConfirmation":true}"""
        )
        assertNull(olderDeployment.photograph)
        assertFalse(
            "a missing key must produce silence, never a promise",
            photographWasNotStored(olderDeployment),
        )
    }

    @Test
    fun `a store reply omits objectDeleted entirely and must still decode`() {
        val result = json.decodeFromString(
            DwRetentionResultDto.serializer(),
            """{"mediaId":"med_1","decision":"STORE","deleted":false,
                "retention":{"decision":"STORE","decidedById":"usr_1",
                             "decidedByName":"Asha Devi","decidedAt":"2026-08-16T09:30:00+00:00"}}"""
        )
        assertEquals(DW_RETENTION_STORE, result.decision)
        assertFalse(result.deleted)
        assertFalse("absent must read as false, not crash", result.objectDeleted)
        assertEquals("Asha Devi", result.retention?.decidedByName)
    }
}
