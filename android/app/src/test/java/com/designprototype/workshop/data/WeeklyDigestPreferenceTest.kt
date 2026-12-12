package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class WeeklyDigestPreferenceTest {
    private val json = ApiClient.json

    @Test
    fun parsesTheEligibleAnswer() {
        val dto = json.decodeFromString<WeeklyDigestPreferenceDto>(
            """
            {"eligible": true, "enabled": false, "emailAvailable": true, "schedule": "Mondays, 08:00 IST",
             "latest": {"id": "c1", "weekStart": "2026-10-19", "waiting": 4, "overdue": 2, "newThisWeek": 11,
                        "coverage": {"label": "Reports in", "value": 41, "of": 58, "percent": 71}}}
            """.trimIndent()
        )
        assertTrue(dto.eligible)
        assertFalse(dto.enabled)
        assertEquals("c1", dto.latest?.id)
        assertEquals(71, dto.latest?.coverage?.percent)
        assertTrue(WeeklyDigestSwitch.visible(dto))
        assertTrue(WeeklyDigestSwitch.description(dto).endsWith("By e-mail and here."))
    }

    @Test
    fun theBodyIsOneField() {
        assertEquals("""{"enabled":false}""", json.encodeToString(WeeklyDigestPreferenceBody.serializer(), WeeklyDigestPreferenceBody(false)))
    }
}
