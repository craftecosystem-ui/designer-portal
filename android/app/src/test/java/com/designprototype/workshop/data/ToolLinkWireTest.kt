package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.jsonObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Test

class ToolLinkWireTest {

    private val outbox = Json { ignoreUnknownKeys = true; encodeDefaults = true }

    private val wire = ApiClient.json

    private fun tool(
        craftIds: List<String>? = null,
        artisanIds: List<String>? = null,
    ) = ToolCreateRequest(
        craftName = "Block Printing",
        place = "Bagru",
        artisanName = "Ram Kumar",
        toolkitName = "Chhapa",
        craftIds = craftIds,
        artisanIds = artisanIds,
    )

    @Test
    fun `a null round-trips through the outbox file and is dropped on the way out`() {
        val stored = outbox.encodeToString(ToolCreateRequest.serializer(), tool())
        assertEquals(
            "the outbox file writes the null explicitly, which is what it has always done",
            JsonNull,
            outbox.parseToJsonElement(stored).jsonObject["craftIds"],
        )

        val replayed = outbox.decodeFromString(ToolCreateRequest.serializer(), stored)
        val body = wire.encodeToJsonElement(ToolCreateRequest.serializer(), replayed).jsonObject
        assertFalse("a null must never reach the server — it is a 422", body.containsKey("craftIds"))
        assertFalse(body.containsKey("artisanIds"))
    }

    @Test
    fun `an empty list survives the outbox and reaches the wire as an empty list`() {
        val stored = outbox.encodeToString(ToolCreateRequest.serializer(), tool(craftIds = emptyList(), artisanIds = emptyList()))
        val replayed = outbox.decodeFromString(ToolCreateRequest.serializer(), stored)
        assertEquals(emptyList<String>(), replayed.craftIds)

        val body = wire.encodeToJsonElement(ToolCreateRequest.serializer(), replayed).jsonObject
        assertEquals(JsonArray(emptyList()), body["craftIds"])
        assertEquals(JsonArray(emptyList()), body["artisanIds"])
    }

    @Test
    fun `the links carry the embedded record, which is what draws an off-page row honestly`() {
        val payload = """
            {"id":"t-1","toolkitName":"Chhapa","craftName":"Bandhani, Block Printing",
             "craftLinks":[{"id":"l-1","toolId":"t-1","craftId":"c-2","craft":{"id":"c-2","name":"Bandhani"}},
                           {"id":"l-2","toolId":"t-1","craftId":"c-1","craft":{"id":"c-1","name":"Block Printing"}}],
             "artisanLinks":[{"id":"l-3","toolId":"t-1","artisanId":"a-1",
                              "artisan":{"id":"a-1","name":"Ram Kumar","place":"Bagru","status":"APPROVED","craftId":"c-1"}}]}
        """.trimIndent()
        val tool = wire.decodeFromString(ToolDetailDto.serializer(), payload)

        assertEquals(listOf("c-2", "c-1"), tool.craftLinks.map { it.craftId })
        assertEquals("Bandhani, Block Printing", tool.craftName)
        assertEquals("Bandhani", tool.craftLinks.first().craft?.name)
        assertEquals("Ram Kumar", tool.artisanLinks.single().artisan?.name)
        assertEquals("Bagru", tool.artisanLinks.single().artisan?.place)
    }
}
