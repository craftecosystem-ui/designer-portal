package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Test

class RecordPatchEncodingTest {

    private val json = Json {
        ignoreUnknownKeys = true
        explicitNulls = false
        isLenient = true
        coerceInputValues = true
    }

    private fun keysOf(encoded: String): Set<String> =
        Regex("\"([A-Za-z_][A-Za-z0-9_]*)\"\\s*:").findAll(encoded).map { it.groupValues[1] }.toSet()

    @Test
    fun `every enum and flag a record form can set is on the wire at its default`() {
        val cases = listOf<Pair<String, Set<String>>>(
            json.encodeToString(
                ArtisanCreateRequest.serializer(),
                ArtisanCreateRequest(name = "n", place = "p")
            ) to setOf("status"),
            json.encodeToString(
                ProductCreateRequest.serializer(),
                ProductCreateRequest(craftName = "c", place = "p", artisanName = "a", productName = "n")
            ) to setOf("productType", "marketDemand", "status"),
            json.encodeToString(
                ToolCreateRequest.serializer(),
                ToolCreateRequest(craftName = "c", place = "p", artisanName = "a", toolkitName = "t")
            ) to setOf("maker", "traditionType", "status"),
            json.encodeToString(
                WorkshopCreateRequest.serializer(),
                WorkshopCreateRequest(title = "t", date = "d", place = "p")
            ) to setOf("workshopType", "status"),
            json.encodeToString(
                ProcessCreateRequest.serializer(),
                ProcessCreateRequest(name = "n", productId = "p")
            ) to setOf("preProcessAvailable", "status"),
        )

        val missing = cases.flatMap { (encoded, required) -> (required - keysOf(encoded)).toList() }
        assertEquals("these keys are dropped from their PATCH body: $missing", emptyList<String>(), missing)
    }
}
