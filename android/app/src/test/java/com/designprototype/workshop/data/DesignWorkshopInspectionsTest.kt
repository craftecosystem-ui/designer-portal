package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DesignWorkshopInspectionsTest {

    private fun eligible(id: String, name: String = id, role: String = "INSPECTOR") =
        DwEligibleInspectorDto(id = id, name = name, email = "$id@example.org", role = role)

    private fun assigned(id: String, name: String = id, role: String = "INSPECTOR") =
        DwInspectorDto(userId = id, name = name, email = "$id@example.org", role = role)

    private val reader = "u-reader"

    private val json = Json {
        ignoreUnknownKeys = true
        explicitNulls = false
        isLenient = true
        coerceInputValues = true
    }

    @Test
    fun `an inspector the server no longer offers is still offered here, ticked and marked`() {
        val choices = dwInspectorChoices(
            eligible = listOf(eligible("u-active")),
            inspectors = listOf(assigned("u-barred")),
            readerId = reader,
            eligibleListComplete = true,
        )

        assertEquals(listOf("u-active", "u-barred"), choices.map { it.userId })
        assertFalse(choices.first { it.userId == "u-active" }.assignedButIneligible)
        assertTrue(
            "an assigned account missing from a COMPLETE eligible list must be marked, or an admin " +
                "cannot tell it from an ordinary option",
            choices.first { it.userId == "u-barred" }.assignedButIneligible
        )
    }

    @Test
    fun `a tick narrowed out by a search is handed back, so the next save cannot end it`() {
        val choices = dwInspectorChoices(
            eligible = listOf(eligible("u-second")),
            inspectors = emptyList(),
            readerId = reader,
            eligibleListComplete = false,
            retained = listOf(eligible("u-first")),
        )
        assertEquals(listOf("u-second", "u-first"), choices.map { it.userId })
        assertTrue("a retained account says nothing about eligibility", choices.none { it.assignedButIneligible })
    }

    @Test
    fun `the reader's own inspection is kept, and never called barred`() {
        val choices = dwInspectorChoices(
            eligible = listOf(eligible("u-a")),
            inspectors = listOf(assigned(reader, role = "ADMIN"), assigned("u-barred")),
            readerId = reader,
            eligibleListComplete = true,
        )

        assertEquals(listOf("u-a", reader, "u-barred"), choices.map { it.userId })
        assertFalse(
            "the reader is missing from the eligible list for being the reader, which says nothing " +
                "about the access list",
            choices.first { it.userId == reader }.assignedButIneligible
        )
        assertTrue(
            "the rule still marks everybody else it can prove",
            choices.first { it.userId == "u-barred" }.assignedButIneligible
        )
    }

    @Test
    fun `the payload is exactly what is ticked - there is no creator row to re-attach`() {
        val selection = DwInspectorSelection.adopt(listOf(assigned("u-a"), assigned("u-b")))
            .withSelection(setOf("u-b", "u-c"))
        assertEquals(setOf("u-c"), selection.added)
        assertEquals(setOf("u-a"), selection.removed)
        assertTrue(selection.dirty)
        assertEquals(setOf("u-b", "u-c"), selection.payload().toSet())
    }

    @Test
    fun `an inspection payload from a server predating readOnly still decodes, and reads as read-only`() {
        val decoded = json.decodeFromString(
            DwInspectionDetailDto.serializer(),
            """{"id":"w-1","title":"Sambalpuri Ikat","stages":{},"completeness":{}}"""
        )
        assertNull(decoded.readOnly)
        assertTrue(dwInspectionIsReadOnly(decoded.readOnly))
    }

    private fun field(
        key: String,
        type: String,
        label: String = key,
        unit: String = "",
        options: List<EnumOption> = emptyList(),
        refModel: String = "",
        refFilterBy: String = "",
    ) = FieldDto(
        key = key, label = label, type = type, unit = unit,
        options = options, refModel = refModel, refFilterBy = refFilterBy,
    )

    private fun entity(vararg fields: FieldDto) =
        EntityDto(key = "e", name = "E", title = "E", fields = fields.toList())

    private val schema = SchemaResponse(version = "v1")

    private fun row(vararg pairs: Pair<String, JsonElement>): Map<String, JsonElement> = mapOf(*pairs)

    @Test
    fun `an enum token the registry no longer offers is printed, never dropped`() {
        val e = entity(field("loom", "ENUM", options = listOf(EnumOption(value = "PIT", label = "Pit loom"))))
        assertEquals(
            DwInspectionReading.Text("Pit loom"),
            dwInspectionFieldReading(schema, e, e.fields[0], row("loom" to JsonPrimitive("PIT")))
        )
        assertEquals(
            DwInspectionReading.Text("FRAME"),
            dwInspectionFieldReading(schema, e, e.fields[0], row("loom" to JsonPrimitive("FRAME")))
        )
    }

    @Test
    fun `a boolean false is an answer and not a blank`() {
        val e = entity(field("hasPower", "BOOL"))
        assertEquals(
            DwInspectionReading.Text("No"),
            dwInspectionFieldReading(schema, e, e.fields[0], row("hasPower" to JsonPrimitive(false)))
        )
        assertEquals(
            DwInspectionReading.Text("Yes"),
            dwInspectionFieldReading(schema, e, e.fields[0], row("hasPower" to JsonPrimitive("yes")))
        )
    }

    @Test
    fun `unanswered fields are counted rather than drawn, and media with files counts as answered`() {
        val e = entity(
            field("name", "TEXT"),
            field("notes", "LONG_TEXT"),
            field("cover", "IMAGE"),
        )
        val answered = row(
            "name" to JsonPrimitive("Sambalpuri"),
            "cover" to JsonPrimitive("m-1"),
        )
        assertEquals(1, dwInspectionUnansweredCount(schema, e, e.fields, answered))
        assertEquals(3, dwInspectionUnansweredCount(schema, e, e.fields, row()))
    }
}
