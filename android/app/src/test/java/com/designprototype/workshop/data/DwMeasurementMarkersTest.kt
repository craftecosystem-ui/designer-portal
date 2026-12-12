package com.designprototype.workshop.data

import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.jsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DwMeasurementMarkersTest {

    private fun geometry() = dwGeometryMarker(DW_TECHNIQUE_SCALE)

    private fun methodOf(body: JsonObject?, column: String): String? =
        (body?.get(column) as? JsonObject)?.get("method")?.jsonPrimitive?.content

    @Test
    fun `an untouched acceptance is marked`() {
        val markers = DwMeasurementMarkers()
        markers.accept("lengthInches", "12.4", geometry())

        val body = markers.body(mapOf("lengthInches" to "12.4"))

        assertEquals("PHOTO_GEOMETRY", methodOf(body, "lengthInches"))
        assertEquals(
            "the technique rides along so a later reader can repeat the geometry",
            "SCALE",
            (body?.get("lengthInches") as JsonObject)["technique"]?.jsonPrimitive?.content,
        )
    }

    @Test
    fun `typing over an accepted reading drops its marker`() {
        val markers = DwMeasurementMarkers()
        markers.accept("lengthInches", "12.4", geometry())

        val body = markers.body(mapOf("lengthInches" to "13"))

        assertNull(
            "a PHOTO_GEOMETRY marker on a hand-typed number is a false claim, and UNRECORDED is honest",
            body,
        )
    }

    @Test
    fun `a vision reading echoes the server's own marker verbatim`() {
        val fromServer = buildJsonObject {
            put("method", JsonPrimitive("VISION_MODEL"))
            put("provider", JsonPrimitive("gemini"))
            put("modelId", JsonPrimitive("gemini-2.5-flash-lite"))
            put("selfReportedConfidence", JsonPrimitive(0.8))
        }
        val markers = DwMeasurementMarkers()
        markers.accept("lengthInches", "12", dwVisionMarker(fromServer))

        val marker = markers.body(mapOf("lengthInches" to "12"))?.get("lengthInches") as JsonObject

        assertEquals(
            "rebuilding it here would lose the confidence, which is the only number on the stamp",
            fromServer,
            marker,
        )
    }

    @Test
    fun `an older server that sent no marker still records that a model produced the number`() {
        val marker = dwVisionMarker(null)

        assertEquals("VISION_MODEL", marker["method"]?.jsonPrimitive?.content)
        assertNull("nothing is invented to fill the gap", marker["provider"])
    }

    @Test
    fun `an unknown technique is dropped rather than sent`() {
        val marker = dwGeometryMarker("TRIANGULATED")

        assertEquals("PHOTO_GEOMETRY", marker["method"]?.jsonPrimitive?.content)
        assertNull(marker["technique"])
    }

    @Test
    fun `a column outside the documented three can never be marked`() {
        val markers = DwMeasurementMarkers()
        listOf("height", "width", "thickness", "weight", "radius", "costOfMaking").forEach {
            markers.accept(it, "5", geometry())
        }

        assertNull(markers.body(mapOf("height" to "5", "width" to "5", "costOfMaking" to "5")))
    }

    @Test
    fun `the marker survives the outbox`() {
        val outbox = kotlinx.serialization.json.Json { ignoreUnknownKeys = true; encodeDefaults = true }
        val markers = DwMeasurementMarkers()
        markers.accept("lengthInches", "12.4", geometry())

        val body = ProductCreateRequest(
            craftName = "Pattachitra",
            place = "Raghurajpur",
            artisanName = "A. Maharana",
            productName = "Palm leaf box",
            lengthInches = 12.4,
            measurementMethods = markers.body(mapOf("lengthInches" to "12.4")),
        )

        val wire = outbox.encodeToString(ProductCreateRequest.serializer(), body)
        val restored = outbox.decodeFromString(ProductCreateRequest.serializer(), wire)

        assertEquals(body.measurementMethods, restored.measurementMethods)
        assertEquals("PHOTO_GEOMETRY", methodOf(restored.measurementMethods, "lengthInches"))
    }

    @Test
    fun `an entry queued before this key existed still replays`() {
        val outbox = kotlinx.serialization.json.Json { ignoreUnknownKeys = true; encodeDefaults = true }
        val legacy = """{"craftName":"Pattachitra","place":"Raghurajpur","artisanName":"A. Maharana",
            |"productName":"Palm leaf box","lengthInches":12.4}""".trimMargin()

        val restored = outbox.decodeFromString(ProductCreateRequest.serializer(), legacy)

        assertNull(restored.measurementMethods)
        assertTrue(restored.lengthInches == 12.4)
    }
}
