package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import retrofit2.HttpException
import retrofit2.Response
import java.io.IOException

class OutboxConflictTest {

    private val queueJson = Json { ignoreUnknownKeys = true; encodeDefaults = true }

    private fun http(code: Int, body: String): HttpException = HttpException(
        Response.error<Any>(code, body.toResponseBody("application/json".toMediaTypeOrNull()))
    )

    private val artisanClash =
        """{"detail":{"code":"artisan_identity_conflict","field":"aadhaarNumber","maskedValue":""" +
            """"XXXX XXXX 4021","message":"Giriraj Prasad (Bhuj) is already recorded with this Aadhaar """ +
            """number. Open that artisan instead of creating a duplicate."}}"""

    private val craftClash = """{"detail":"Craft name already exists"}"""

    private val interviewClash =
        """{"detail":"An interview already exists for this exact set of artisans. There is a single """ +
            """shared entry per artisan set — open it to add or view answers instead of creating another."}"""

    private val extraForbidden =
        """{"detail":[{"type":"extra_forbidden","loc":["body","merge"],""" +
            """"msg":"Extra inputs are not permitted","input":true}]}"""

    private val fieldInvalid =
        """{"detail":[{"type":"string_too_long","loc":["body","name"],""" +
            """"msg":"String should have at most 200 characters"}]}"""

    private fun entry(
        failure: String? = null,
        skewRun: String? = null,
        conflict: Boolean = false,
        media: List<PendingMedia> = emptyList(),
    ) = PendingEntry(
        id = "entry-1",
        type = "artisan",
        payloadJson = """{"name":"Giriraj Prasad","aadhaarNumber":"XXXXXXXX4021"}""",
        label = "Giriraj Prasad",
        createdAt = "2026-08-27T10:00:00Z",
        media = media,
        failure = failure,
        skewRun = skewRun,
        conflict = conflict,
    )

    private fun staged(name: String) = PendingMedia(
        localPath = "/data/user/0/app/files/outbox/media/$name",
        originalFilename = name,
        mimeType = "image/jpeg",
        mediaType = "IMAGE",
    )

    @Test
    fun `every create route this outbox replays has its 409 recognised`() {
        assertTrue(isConflictRefusal(http(409, artisanClash)))
        assertTrue(isConflictRefusal(http(409, craftClash)))
        assertTrue(isConflictRefusal(http(409, interviewClash)))
    }

    @Test
    fun `nothing else in the triage table is mistaken for a clash`() {
        assertFalse("401 is the credential, not the record", isConflictRefusal(http(401, """{"detail":"x"}""")))
        assertFalse(isConflictRefusal(http(408, """{"detail":"x"}""")))
        assertFalse(isConflictRefusal(http(429, """{"detail":"x"}""")))
        assertFalse(isConflictRefusal(http(422, extraForbidden)))
        assertFalse(isConflictRefusal(http(422, fieldInvalid)))
        assertFalse(isConflictRefusal(http(403, """{"detail":"You may not create artisans."}""")))
        assertFalse(isConflictRefusal(http(404, """{"detail":"Not found"}""")))
        assertFalse(isConflictRefusal(http(500, """{"detail":"boom"}""")))
        assertFalse(isConflictRefusal(IOException("Unable to resolve host")))
        assertFalse(isConflictRefusal(IllegalStateException("Unknown offline entry type: wat")))
    }

    @Test
    fun `a clash is never stamped as a disagreement between builds`() {
        val refusal = http(409, artisanClash).apiRefusal("The server rejected this record.")
        assertFalse("only a 422 carrying extra_forbidden is a skew", refusal.schemaSkew)

        val queued = entry(
            failure = outboxConflictSentence(refusal.message, files = 3, isCorrection = false),
            skewRun = if (refusal.schemaSkew) APP_RUN else null,
            conflict = true,
        )
        assertNull(queued.skewRun)
        assertTrue(
            "the automatic pass must park a clash for a person, exactly as it parks any other answered refusal",
            blocksRetry(queued.failure != null, queued.skewRun),
        )
    }

    @Test
    fun `the flag survives a write and a read of the queue file`() {
        val stamped = entry(failure = "clash", conflict = true, media = listOf(staged("IMG_0001.jpg")))
        val round = queueJson.decodeFromString(
            PendingEntry.serializer(),
            queueJson.encodeToString(PendingEntry.serializer(), stamped)
        )

        assertTrue(round.conflict)
        assertEquals(stamped.media, round.media)
        assertTrue(outboxFailureRows(listOf(round)).single().conflict)
    }
}
