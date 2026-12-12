package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DwStageCaptureTest {
    private fun p(value: Any): JsonElement = when (value) {
        is Int -> JsonPrimitive(value)
        is String -> JsonPrimitive(value)
        else -> error("unsupported")
    }

    private val sketchNo = FieldDto(key = "sketchNo", type = "TEXT", autoNumber = "S")

    @Test
    fun `a code follows the highest one used and never collides with a typed one`() {
        assertEquals(JsonPrimitive("S-01"), DwAutoNumber.nextNumber(sketchNo, emptyList()))
        assertEquals(
            JsonPrimitive("S-08"),
            DwAutoNumber.nextNumber(sketchNo, listOf(mapOf("sketchNo" to p("S-01")), mapOf("sketchNo" to p("s-07")))),
        )
        assertEquals(
            JsonPrimitive("S-03"),
            DwAutoNumber.nextNumber(sketchNo, listOf(mapOf("sketchNo" to p("Sk1")), mapOf("sketchNo" to p("Runner")))),
        )
    }

    @Test
    fun `only new rows are numbered, in order, and an existing number is never touched`() {
        val entity = EntityDto(key = "sketch", fields = listOf(sketchNo))
        val old = listOf("a" to mapOf("sketchNo" to p("S-01")), "b" to mapOf<String, JsonElement>())
        val next = DwAutoNumber.apply(entity, old, old + listOf("c" to emptyMap(), "d" to emptyMap()), null)
        assertEquals("S-01", next[0].second["sketchNo"]?.jsonPrimitive?.content)
        assertNull(next[1].second["sketchNo"])
        assertEquals("S-03", next[2].second["sketchNo"]?.jsonPrimitive?.content)
        assertEquals("S-04", next[3].second["sketchNo"]?.jsonPrimitive?.content)
    }

    @Test
    fun `the computed patch writes only what differs, and nothing it cannot count`() {
        val collections = mapOf(
            "participant" to listOf(
                "r1" to mapOf("name" to p("Asha"), "gender" to p("F"), "attendedDays" to p(5)),
                "r2" to mapOf("name" to p("Ravi"), "absentDays" to JsonArray(listOf(p("1")))),
            ),
        )
        val assist = DwStageAssistDto(attendanceDays = listOf(1, 2, 3, 4, 5))
        val patch = dwComputedPatch(DW_ROSTER, assist, mapOf("totalArtisans" to p(40)), collections)
        assertEquals(JsonPrimitive(2), patch.singleton["totalArtisans"])
        assertEquals(JsonPrimitive(1), patch.singleton["womenParticipants"])
        val rows = patch.rows["participant"]!!.toMap()
        assertEquals(5, rows["r1"]!!["attendedDays"]!!.jsonPrimitive.content.toInt())
        assertEquals(4, rows["r2"]!!["attendedDays"]!!.jsonPrimitive.content.toInt())

        val legacy = dwComputedPatch(DW_ROSTER, assist, mapOf("totalArtisans" to p(25)), emptyMap())
        assertTrue(legacy.singleton.isEmpty())
    }

    @Test
    fun `a typed legacy days-attended stands until the row is ticked`() {
        val legacy = mapOf("name" to p("Asha"), "attendedDays" to p(3))
        val days = listOf(1, 2, 3, 4, 5)
        assertTrue(DwStageComputed.isLegacyAttendance(legacy))
        assertNull(DwStageComputed.attendedDays(legacy, days))
        assertNull(DwStageComputed.rosterValues(listOf(legacy, mapOf("name" to p("Ravi"))), days).completed)
        val ticked = legacy + ("absentDays" to JsonArray(emptyList()))
        assertEquals(5, DwStageComputed.attendedDays(ticked, days))

        val patch = dwComputedPatch(
            DW_ROSTER,
            DwStageAssistDto(attendanceDays = days),
            emptyMap(),
            mapOf("participant" to listOf("r1" to legacy, "r2" to mapOf("name" to p("Ravi")))),
        )
        val rows = patch.rows["participant"]!!.toMap()
        assertEquals(legacy, rows["r1"])
        assertEquals(5, rows["r2"]!!["attendedDays"]!!.jsonPrimitive.content.toInt())
        assertEquals(JsonArray(emptyList()), rows["r2"]!!["absentDays"])
    }

    @Test
    fun `a FILL lands on blank boxes only and an ADD_ROWS stays offered until tapped`() {
        val fill = DwAssistSuggestionDto(
            id = "reportSettings:template", kind = "FILL", entityKey = "reportSettings",
            values = mapOf("templateId" to p("PHOTO_CATALOGUE")),
        )
        assertTrue(DwStageAssist.stillApplies(fill, emptyMap(), emptyMap()))
        assertFalse(DwStageAssist.stillApplies(fill, mapOf("templateId" to p("DCH_STANDARD")), emptyMap()))
        val use = fill.copy(entityKey = "prototype", rowKey = "p1", values = mapOf("materialCost" to p("150.50")), replaces = true)
        val rows = mapOf("prototype" to listOf("local" to mapOf("_entryId" to p("p1"), "materialCost" to p("100.00"))))
        assertTrue(DwStageAssist.stillApplies(use, emptyMap(), rows))
        assertEquals("Use", DwStageAssist.actionWord(fill))
        assertEquals("Add 3", DwStageAssist.actionWord(fill.copy(kind = "ADD_ROWS", rows = List(3) { emptyMap() })))
        assertEquals("Record", DwStageAssist.actionWord(fill.copy(kind = "ADD_ROWS", due = true)))
    }

    @Test
    fun `the server's assist payload decodes`() {
        val json = Json { ignoreUnknownKeys = true }
        val decoded = json.decodeFromString(
            DwStageAssistDto.serializer(),
            """{"stageKey":"X","suggestions":[{"id":"a","kind":"ADD_ROWS","entityKey":"workshopScheduleDay","rowKey":null,
               "title":"Fill the schedule","detail":"","rows":[{"dayNumber":2,"date":"2026-10-06"}]}],
               "computed":{"singleton":{"totalArtisans":3,"womenParticipants":null},"rows":{}},
               "attendanceDays":[1,2],"startDate":"2026-10-05","futureKey":true}""",
        )
        assertEquals(1, decoded.suggestions.single().rows.size)
        assertEquals(3, decoded.computed.singleton["totalArtisans"])
        assertNull(decoded.computed.singleton["womenParticipants"])
        assertEquals("2026-10-05", decoded.startDate)
    }

    private companion object {
        const val DW_ROSTER = "WORKSHOP_PLAN_PARTICIPANTS_OPENING"
    }
}
