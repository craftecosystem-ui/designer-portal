package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class OutboxClientKeyTest {

    private val queueJson = Json { ignoreUnknownKeys = true; encodeDefaults = true }

    @Test
    fun `the four guarded record types get a key on a create`() {
        for (type in listOf("workshop", "product", "tool", "process")) {
            assertTrue(type, outboxMintsClientKey(type, targetId = null))
        }
    }

    @Test
    fun `a correction never gets one, whatever record type it corrects`() {
        for (type in listOf("workshop", "product", "tool", "process", "artisan", "craft")) {
            assertFalse(type, outboxMintsClientKey(type, targetId = "rec-1"))
        }
    }

    @Test
    fun `a key survives the round trip through the queue file`() {
        val entry = PendingEntry(
            id = "e1",
            type = "product",
            payloadJson = """{"productName":"Bowl"}""",
            label = "Bowl",
            createdAt = "2026-09-03T10:00:00Z",
            clientKey = "3f2b0f8a-0000-4000-8000-000000000001",
        )
        val reread = queueJson.decodeFromString<PendingEntry>(
            queueJson.encodeToString(PendingEntry.serializer(), entry)
        )
        assertEquals(entry.clientKey, reread.clientKey)
    }

    @Test
    fun `a set key is sent, on all four request classes`() {
        val product = ApiClient.json.encodeToString(
            ProductCreateRequest.serializer(),
            ProductCreateRequest(
                craftName = "Pottery", place = "Bhuj", artisanName = "G", productName = "Bowl",
                clientKey = "k-p",
            ),
        )
        val tool = ApiClient.json.encodeToString(
            ToolCreateRequest.serializer(),
            ToolCreateRequest(
                craftName = "Pottery", place = "Bhuj", artisanName = "G", toolkitName = "Chisel",
                clientKey = "k-t",
            ),
        )
        val workshop = ApiClient.json.encodeToString(
            WorkshopCreateRequest.serializer(),
            WorkshopCreateRequest(
                title = "Bhuj visit", date = "2026-09-03", place = "Bhuj", clientKey = "k-w",
            ),
        )
        val process = ApiClient.json.encodeToString(
            ProcessCreateRequest.serializer(),
            ProcessCreateRequest(name = "Throwing", productId = "p1", clientKey = "k-pr"),
        )
        assertTrue(product.contains("\"clientKey\":\"k-p\""))
        assertTrue(tool.contains("\"clientKey\":\"k-t\""))
        assertTrue(workshop.contains("\"clientKey\":\"k-w\""))
        assertTrue(process.contains("\"clientKey\":\"k-pr\""))
    }
}
