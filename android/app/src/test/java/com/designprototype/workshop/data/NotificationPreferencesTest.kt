package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class NotificationPreferencesTest {
    private val json = Json { ignoreUnknownKeys = true; explicitNulls = false; encodeDefaults = false }

    @Test
    fun `an older server's answer reads as everything on`() {
        val dto = json.decodeFromString(NotificationPreferencesDto.serializer(), """{"available":true,"emailReviewNotes":false}""")
        assertTrue(dto.available)
        assertFalse(dto.emailReviewNotes)
        assertTrue(dto.emailWorkshopUpdates && dto.emailAccessNotices)
        assertEquals(HandInMail.EACH, dto.emailHandInNotices)
        assertFalse(dto.reviewsHandIns)
    }

    @Test
    fun `a save sends only the changed field`() {
        val body = json.encodeToString(NotificationPreferencesUpdate.serializer(), EmailSwitch.WORKSHOP_UPDATES.update(false))
        assertEquals("""{"emailWorkshopUpdates":false}""", body)
    }
}
