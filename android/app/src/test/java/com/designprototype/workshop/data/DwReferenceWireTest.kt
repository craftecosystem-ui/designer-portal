package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DwReferenceWireTest {

    private val json = Json {
        ignoreUnknownKeys = true
        explicitNulls = false
        isLenient = true
        coerceInputValues = true
    }

    private fun decode(raw: String) = json.decodeFromString(DwReferenceResponseDto.serializer(), raw)

    @Test
    fun `the live payload decodes to a populated option list`() {
        val payload = decode(LIVE_PAYLOAD)

        assertEquals(2, payload.options.size)
        assertEquals("cmsiusb3a002yrmg1gnl4mfc1", payload.options.first().id)
        assertEquals("Inline Edit Artisan 1786101615619", payload.options.first().label)
    }

    @Test
    fun `an option carries the second line the server calls sublabel`() {
        val option = decode(LIVE_PAYLOAD).options.first()
        assertTrue("the sublabel is missing: '${option.hint}'", option.hint.contains("Barpali"))
    }

    @Test
    fun `an option carries the data that hydrates the row`() {
        val data = decode(LIVE_PAYLOAD).options.first().data
        assertEquals("Barpali", data["village"]?.toString()?.trim('"'))
    }

    @Test
    fun `the flags the picker has to speak about are read`() {
        val payload = decode(LIVE_PAYLOAD)
        assertEquals("Artisan", payload.model)
        assertEquals("ALL", payload.scope)
        assertTrue(payload.truncated)
        assertFalse(payload.scopedToWorkshop)
        assertFalse(payload.filtered)
    }

    @Test
    fun `a sketch payload carries the flag on the row and the word on the answer`() {
        val payload = decode(SKETCH_PAYLOAD)
        assertTrue(payload.tentativeFirst)
        assertEquals("Tentative", payload.tentativeLabel)
        assertEquals(listOf(true, false), payload.options.map { it.tentative })
        assertEquals("ent_2", payload.options.first().id)
    }

    @Test
    fun `a list cached by an older build decodes without losing its options`() {
        val legacy = """{"model":"DwSketch","filteredBy":"","items":[{"id":"a1","label":"Tote"}]}"""
        val list = json.decodeFromString(DwReferenceList.serializer(), legacy)
        assertEquals(1, list.items.size)
        assertEquals("", list.tentativeLabel)
        assertFalse(list.items.first().tentative)
    }

    private companion object {
        const val LIVE_PAYLOAD = """
{
  "model": "Artisan",
  "scope": "ALL",
  "scopedToWorkshop": false,
  "filtered": false,
  "truncated": true,
  "options": [
    {
      "id": "cmsiusb3a002yrmg1gnl4mfc1",
      "label": "Inline Edit Artisan 1786101615619",
      "sublabel": "Ikat weaving 05584d59 · Barpali",
      "data": {
        "name": "Inline Edit Artisan 1786101615619",
        "specialisation": "Ikat weaving 05584d59",
        "village": "Barpali"
      }
    },
    {
      "id": "cmsiuwde0003vrmg1vzdriyqu",
      "label": "Inline Edit Artisan 1786101805173",
      "sublabel": "Ikat weaving 05584d59 · Barpali",
      "data": {
        "name": "Inline Edit Artisan 1786101805173",
        "specialisation": "Ikat weaving 05584d59",
        "village": "Barpali"
      }
    }
  ]
}
"""

        const val SKETCH_PAYLOAD = """
{
  "model": "DwSketch",
  "scope": "WORKSHOP",
  "scopedToWorkshop": true,
  "filtered": false,
  "truncated": false,
  "outOfScope": false,
  "outOfScopeOption": null,
  "tentativeFirst": true,
  "tentativeLabel": "Tentative",
  "options": [
    { "id": "ent_2", "label": "Shoulder bag", "sublabel": "", "data": {}, "tentative": true },
    { "id": "ent_1", "label": "Market tote", "sublabel": "Indigo, first pass", "data": {}, "tentative": false }
  ]
}
"""
    }
}
