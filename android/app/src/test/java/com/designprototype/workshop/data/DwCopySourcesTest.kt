package com.designprototype.workshop.data

import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DwCopySourcesTest {

    @Test
    fun `a copy never overwrites an answer`() {
        val current = mapOf("history" to JsonPrimitive("Typed here"), "geography" to JsonPrimitive("  "))
        val source = mapOf(
            "history" to JsonPrimitive("Earlier"),
            "geography" to JsonPrimitive("Hills"),
            "craftIntroduction" to JsonPrimitive("Ajrakh"),
        )
        val filled = dwCopyIntoEmpty(current, source)
        assertEquals(setOf("geography", "craftIntroduction"), filled.keys)
        assertTrue(dwIsEmptyValue(JsonArray(emptyList())))
        assertFalse(dwIsEmptyValue(JsonObject(mapOf("blocks" to JsonArray(emptyList())))))
    }

    @Test
    fun `the save body carries copiedFrom only when there is a copy`() {
        val empty = ApiClient.json.encodeToString(StageSaveBody.serializer(), StageSaveBody(replaceCollections = false))
        assertFalse("copiedFrom" in empty)
        val copied = ApiClient.json.encodeToString(
            StageSaveBody.serializer(),
            StageSaveBody(replaceCollections = false, copiedFrom = mapOf("history" to "w0")),
        )
        assertTrue("\"copiedFrom\":{\"history\":\"w0\"}" in copied)
    }
}
