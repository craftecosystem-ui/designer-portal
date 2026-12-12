package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class RecordEditAccessTest {

    @Test
    fun fill_empty_locks_only_filled_fields() {
        assertTrue(fieldLocked("FILL_EMPTY", "Ramesh"))
        assertFalse(fieldLocked("FILL_EMPTY", ""))
        assertFalse(fieldLocked("FILL_EMPTY", null))
        assertFalse(fieldLocked("FULL", "Ramesh"))
        assertFalse(fieldLocked(null, "Ramesh"))
        assertEquals(FILL_EMPTY_NOTE, editAccessNote("FILL_EMPTY"))
        assertEquals(VIEW_ONLY_NOTE, editAccessNote("NONE"))
        assertNull(editAccessNote("FULL"))
        assertNull(editAccessNote(null))
    }

    @Test
    fun detail_answers_without_edit_access_still_decode() {
        val json = Json { ignoreUnknownKeys = true }
        val detail = json.decodeFromString(ArtisanDetailDto.serializer(), """{"id":"a1","name":"Ramesh"}""")
        assertNull(detail.editAccess)
        val limited = json.decodeFromString(ToolDetailDto.serializer(), """{"id":"t1","editAccess":"FILL_EMPTY"}""")
        assertEquals("FILL_EMPTY", limited.editAccess)
    }
}
