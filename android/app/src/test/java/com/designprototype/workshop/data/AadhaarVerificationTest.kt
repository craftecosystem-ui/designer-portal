package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class AadhaarVerificationTest {
    private val json = Json { ignoreUnknownKeys = true; explicitNulls = false }

    @Test
    fun `an account with no features key reads as everything off`() {
        val cached = json.decodeFromString(
            UserDto.serializer(),
            """{"id":"u1","email":"a@example.org","name":"A","role":"RESEARCHER"}""",
        )
        assertEquals(AadhaarFeatures.OFF, AadhaarFeatures.of(cached))
        assertFalse(AadhaarFeatures.of(null).enabled)
    }

    @Test
    fun `each switch turns on only its own method`() {
        val user = json.decodeFromString(
            UserDto.serializer(),
            """{"id":"u1","email":"a@example.org","name":"A","role":"RESEARCHER",
               "features":{"aadhaarOfflineVerification":true,"aadhaarOnlineAuth":false}}""",
        )
        val features = AadhaarFeatures.of(user)
        assertTrue(features.offline)
        assertFalse(features.online)
        assertTrue(features.enabled)
    }
}
