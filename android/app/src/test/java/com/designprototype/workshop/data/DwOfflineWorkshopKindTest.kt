package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class DwOfflineWorkshopKindTest {

    private val json = Json { ignoreUnknownKeys = true; encodeDefaults = true }

    @Test
    fun `a draft from before the field decodes as no type stated`() {
        val beforeTheField = """
            {"schemaVersion":2,"workshopId":"w-1","title":"Bagru winter","templateId":"DCH_STANDARD"}
        """.trimIndent()
        val draft = json.decodeFromString(WorkshopDraft.serializer(), beforeTheField)
        assertNull(draft.workshopKind)
        assertEquals("Bagru winter", draft.title)
        assertEquals(WORKSHOP_DRAFT_SCHEMA_VERSION, draft.schemaVersion)
    }
}
