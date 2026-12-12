package com.designprototype.workshop.data

import kotlinx.serialization.builtins.ListSerializer
import kotlinx.serialization.json.Json
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import retrofit2.HttpException
import retrofit2.Response
import java.io.IOException

class OutboxDanglingReferenceTest {

    private val queueJson = Json { ignoreUnknownKeys = true; encodeDefaults = true }

    private fun http(code: Int, body: String): HttpException = HttpException(
        Response.error<Any>(code, body.toResponseBody("application/json".toMediaTypeOrNull()))
    )

    private val notFound = """{"detail":"Record not found"}"""

    private val namedMissing =
        """{"detail":[{"type":"value_error","loc":["body","designWorkshopId"],""" +
            """"msg":"Value error, That design workshop does not exist."}]}"""

    private val artisanClash =
        """{"detail":{"code":"artisan_identity_conflict","message":"Giriraj Prasad (Bhuj) is already """ +
            """recorded with this Aadhaar number."}}"""

    private val bothLinks =
        """{"name":"Giriraj Prasad","place":"Bhuj","workshopId":"wk_1","designWorkshopId":"dw_9"}"""

    private val oneLink = """{"name":"Giriraj Prasad","place":"Bhuj","designWorkshopId":"dw_9"}"""

    private val noLinks = """{"name":"Giriraj Prasad","place":"Bhuj"}"""

    private fun entry(
        payload: String = oneLink,
        failure: String? = null,
        unfiled: Map<String, String> = emptyMap(),
        danglingField: String? = null,
    ) = PendingEntry(
        id = "entry-1",
        type = "artisan",
        payloadJson = payload,
        label = "Giriraj Prasad",
        createdAt = "2026-08-29T10:00:00Z",
        failure = failure,
        unfiled = unfiled,
        danglingField = danglingField,
    )

    @Test
    fun `a missing reference is recognised and nothing else in the triage table is`() {
        assertTrue("require_record's 404", isMissingReferenceRefusal(http(404, notFound)))
        assertTrue("a validator's 422", isMissingReferenceRefusal(http(422, namedMissing)))

        assertFalse(isMissingReferenceRefusal(http(401, notFound)))
        assertFalse(isMissingReferenceRefusal(http(408, notFound)))
        assertFalse(isMissingReferenceRefusal(http(429, notFound)))
        assertFalse(isMissingReferenceRefusal(http(500, notFound)))
        assertFalse(isMissingReferenceRefusal(http(409, artisanClash)))
        assertFalse(isConflictRefusal(http(404, notFound)))
        assertFalse(isMissingReferenceRefusal(IOException("Unable to resolve host")))
        assertFalse(isMissingReferenceRefusal(IllegalStateException("Unknown offline entry type: wat")))
    }

    @Test
    fun `the server's own field name wins over anything read off the payload`() {
        val refusal = http(422, namedMissing).apiRefusal("fallback")
        assertEquals(listOf("designWorkshopId"), refusal.namedFields)
        assertEquals(
            listOf("designWorkshopId"),
            danglingReferenceCandidates(payload = bothLinks, named = refusal.namedFields),
        )
        val nested = http(
            422,
            """{"detail":[{"type":"value_error","loc":["body","steps",0,"productId"],"msg":"x"}]}""",
        ).apiRefusal("fallback")
        assertEquals(listOf("steps", "productId"), nested.namedFields)
        assertFalse("\"body\" must never reach the caller", "body" in nested.namedFields)
    }

    @Test
    fun `a 404 that names no field offers every id the record actually sent, and only those`() {
        assertEquals(
            listOf("designWorkshopId", "workshopId"),
            danglingReferenceCandidates(payload = bothLinks),
        )
        assertEquals(listOf("designWorkshopId"), danglingReferenceCandidates(payload = oneLink))
        assertEquals(emptyList<String>(), danglingReferenceCandidates(payload = noLinks))
        assertEquals(
            emptyList<String>(),
            danglingReferenceCandidates(payload = """{"name":"x","designWorkshopId":""}"""),
        )
        assertEquals(
            emptyList<String>(),
            danglingReferenceCandidates(payload = """{"name":"x","designWorkshopId":null}"""),
        )
        assertEquals(emptyList<String>(), danglingReferenceCandidates(payload = "not json at all"))
    }

    @Test
    fun `a 422 about a value is never dressed up as a missing reference`() {
        val badField = http(
            422,
            """{"detail":[{"type":"string_too_long","loc":["body","name"],""" +
                """"msg":"String should have at most 200 characters"}]}""",
        ).apiRefusal("The server rejected this record.")
        assertEquals(
            emptyList<String>(),
            danglingReferenceCandidates(
                payload = bothLinks,
                named = badField.namedFields,
                isCorrection = true,
                namedOnly = true,
            ),
        )
        assertEquals(
            listOf("designWorkshopId"),
            danglingReferenceCandidates(
                payload = bothLinks,
                named = http(422, namedMissing).apiRefusal("x").namedFields,
                isCorrection = true,
                namedOnly = true,
            ),
        )
        assertEquals(
            listOf(TARGET_RECORD_KEY, "designWorkshopId", "workshopId"),
            danglingReferenceCandidates(payload = bothLinks, isCorrection = true, namedOnly = false),
        )
    }

    @Test
    fun `a row written by this build round-trips through the queue file unchanged`() {
        val written = entry(
            unfiled = mapOf("designWorkshopId" to UNFILED_BY_CHOICE, "workshopId" to UNFILED_NO_OPTIONS),
            failure = "…",
            danglingField = "designWorkshopId,workshopId",
        )
        val text = queueJson.encodeToString(ListSerializer(PendingEntry.serializer()), listOf(written))
        val back = queueJson.decodeFromString<List<PendingEntry>>(text).single()
        assertEquals(written, back)
        assertEquals(setOf("designWorkshopId"), back.clearedLinkKeys)
        assertEquals(setOf("workshopId"), back.emptyPickerKeys)
        assertEquals(listOf("designWorkshopId", "workshopId"), back.danglingKeys)
    }
}
