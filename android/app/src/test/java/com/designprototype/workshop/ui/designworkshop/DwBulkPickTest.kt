package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.data.DwReferenceOption
import com.designprototype.workshop.data.EntityDto
import com.designprototype.workshop.data.FieldDto
import com.designprototype.workshop.data.SchemaResponse
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class DwBulkPickTest {

    private fun ref(key: String, model: String, tier: String = "BASIC", filterBy: String = "") =
        FieldDto(key = key, label = key, type = "REF", tier = tier, refModel = model, refFilterBy = filterBy)

    @Test
    fun `picked records become hydrated rows, skipping ones already on the list`() {
        val field = ref("participantRef", "DwParticipant").copy(refHydration = mapOf("name" to "name"))
        val writable = mapOf("participantRef" to field, "name" to FieldDto(key = "name", type = "TEXT"))
        val options = listOf(
            DwReferenceOption(id = "p1", label = "Ramesh", data = buildJsonObject { put("name", "Ramesh") }),
            DwReferenceOption(id = "p2", label = "Sita", data = buildJsonObject { put("name", "Sita") }),
        )
        val outcome = dwBulkAdd(options, field, writable, alreadyChosen = setOf("p1"), stageEntries = 3)
        assertEquals(1, outcome.created.size)
        assertEquals(JsonPrimitive("p2"), outcome.created[0]["participantRef"])
        assertEquals(JsonPrimitive("Sita"), outcome.created[0]["name"])
        assertNull(dwBulkRefusal(outcome))
    }

    @Test
    fun `a bulk add past the stage cap takes what fits and names what did not`() {
        val field = ref("participantRef", "DwParticipant")
        val options = (1..10).map { DwReferenceOption(id = "p$it", label = "Name $it") }
        val outcome = dwBulkAdd(options, field, mapOf(field.key to field), emptySet(), stageEntries = 497)
        assertEquals(3, outcome.created.size)
        assertEquals(
            "Added 3 of 10 — room for 3 on this stage. Not added: Name 4, Name 5, Name 6, Name 7, Name 8, " +
                "Name 9 and 1 more. Delete rows to make room.",
            dwBulkRefusal(outcome),
        )
    }
}
