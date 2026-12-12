package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.data.DwFieldType
import com.designprototype.workshop.data.DwReferenceOption
import com.designprototype.workshop.data.DwValues
import com.designprototype.workshop.data.EntityDto
import com.designprototype.workshop.data.FieldDto
import com.designprototype.workshop.data.SchemaResponse
import com.designprototype.workshop.data.StageDto
import com.designprototype.workshop.data.field
import com.designprototype.workshop.data.liveFields
import com.designprototype.workshop.report.toPlain
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class DwReferenceCarryParityTest {

    private val json = Json { ignoreUnknownKeys = true; isLenient = true; coerceInputValues = true }

    private fun repoFile(vararg relative: String): File {
        var dir: File? = File(".").absoluteFile
        while (dir != null) {
            for (path in relative) {
                val candidate = File(dir, path)
                if (candidate.isFile) return candidate
            }
            dir = dir.parentFile
        }
        throw AssertionError("none of ${relative.toList()} found from ${File(".").absolutePath}")
    }

    private val registry: SchemaResponse = json.decodeFromString(
        SchemaResponse.serializer(),
        repoFile(
            "src/main/assets/design-workshop-schema.json",
            "app/src/main/assets/design-workshop-schema.json",
            "android/app/src/main/assets/design-workshop-schema.json",
        ).readText()
    )

    private fun existingProduct(): EntityDto = registry.stages
        .flatMap { it.entities }
        .first { it.key == "existingProduct" }

    private fun boxesOf(entity: EntityDto) = entity.liveFields.associateBy { it.key }

    private fun carry(entity: EntityDto, refKey: String, data: Map<String, JsonElement>): Map<String, JsonElement> {
        val writable = boxesOf(entity)
        val mapping = writable.getValue(refKey).refHydration
        return hydratedValues(
            DwReferenceOption(id = "rec-1", data = JsonObject(data)),
            mapping,
            writable,
        )
    }

    @Test
    fun `a category token this build's enum list does not contain is dropped, not written`() {
        val entity = existingProduct()
        val carried = carry(entity, "productRef", mapOf(
            "name" to JsonPrimitive("Sambalpuri saree"),
            "category" to JsonPrimitive("RAW_MATERIAL"),
        ))
        assertEquals(JsonPrimitive("Sambalpuri saree"), carried["name"])
        assertFalse(
            "a token no dropdown on this device can draw was stored: $carried",
            carried.containsKey("category"),
        )
        val marks = DwValues.validate(entity, carried, enforceRequired = false)
        assertTrue("hydration left a mark the designer cannot act on: $marks", marks.isEmpty())
    }

    @Test
    fun `prose bound for a rich-text box arrives as a document, not as a bare string`() {
        val entity = existingProduct()
        val problems = entity.field("problems")
        assertEquals("this test is pinned to a RICH_TEXT box", "RICH_TEXT", problems?.type)

        val stored = DwValues.coerceHydrated(problems!!, JsonPrimitive("The warp snaps in the dry months."))
        assertTrue("a bare string reached a RICH_TEXT box: $stored", stored is JsonObject)
        assertTrue("the document has no blocks: $stored", (stored as JsonObject).containsKey("blocks"))
        assertEquals("The warp snaps in the dry months.", toPlain(stored))
    }

    @Test
    fun `a free-metadata answer the target's type cannot hold is dropped rather than stored`() {
        val participant = registry.stages.flatMap { it.entities }.first { it.key == "participant" }
        val years = participant.field("experienceYears")!!
        assertEquals("INT", years.type)
        assertNull(DwValues.coerceHydrated(years, JsonPrimitive("12 years")))
        assertEquals(JsonPrimitive(12L), DwValues.coerceHydrated(years, JsonPrimitive("12")))
    }

    @Test
    fun `a reference list cached before a widening hydrates what it has and clears nothing`() {
        val participant = registry.stages.flatMap { it.entities }.first { it.key == "participant" }
        val writable = boxesOf(participant)
        val mapping = writable.getValue("artisanRef").refHydration

        val old = DwReferenceOption(
            id = "a1",
            data = buildJsonObject {
                put("name", JsonPrimitive("Latha Devi"))
                put("village", JsonPrimitive("Barpali"))
            },
        )
        val typedByHand = mapOf<String, JsonElement>("phone" to JsonPrimitive("+91 98765 43210"))
        val patch = hydrationPatch(
            hydratedValues(old, mapping, writable),
            lastHydration = emptyMap(),
            current = typedByHand,
            writable = writable,
        )

        assertEquals(JsonPrimitive("Latha Devi"), patch["name"])
        assertEquals(JsonPrimitive("Barpali"), patch["village"])
        assertFalse(
            "a key the cached record could not have carried was written anyway: $patch",
            patch.containsKey("specialisation"),
        )
        assertFalse(
            "a number the designer typed in the room was cleared by a stale cached record: $patch",
            patch.containsKey("phone"),
        )
    }
}
