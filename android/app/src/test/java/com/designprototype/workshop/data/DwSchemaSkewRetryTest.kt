package com.designprototype.workshop.data

import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import retrofit2.HttpException
import retrofit2.Response

class DwSchemaSkewRetryTest {

    private fun http(code: Int, body: String): HttpException = HttpException(
        Response.error<Any>(code, body.toResponseBody("application/json".toMediaTypeOrNull()))
    )

    private val extraForbidden =
        """{"detail":[{"type":"extra_forbidden","loc":["body","entries",0,"merge"],""" +
            """"msg":"Extra inputs are not permitted","input":true}]}"""

    private val fieldInvalid =
        """{"detail":[{"type":"string_too_long","loc":["body","title"],""" +
            """"msg":"String should have at most 200 characters"}]}"""

    private val previousRun = "run-that-recorded-the-refusal"

    @Test
    fun `a schema refusal is not re-sent by the run that recorded it`() {
        assertTrue(blocksRetry(permanent = true, skewRun = APP_RUN))
    }

    @Test
    fun `a stage refused for a schema reason is retried after an update, and a rejected answer is not`() {
        val skew = http(422, extraForbidden).apiRefusal("the server refused this stage.")
        val rejected = http(422, fieldInvalid).apiRefusal("the server refused this stage.")

        val recordedForSkew = StageSyncRecord(
            failure = skew.message,
            permanent = true,
            skewRun = if (skew.schemaSkew) previousRun else null,
        )
        val recordedForRejection = StageSyncRecord(
            failure = rejected.message,
            permanent = true,
            skewRun = if (rejected.schemaSkew) previousRun else null,
        )

        assertFalse(
            "the next run tries the stage again, so a server that has been updated simply takes it",
            blocksRetry(recordedForSkew.permanent, recordedForSkew.skewRun)
        )
        assertTrue(
            "while an answer the validator rejected still waits for the person who typed it",
            blocksRetry(recordedForRejection.permanent, recordedForRejection.skewRun)
        )
        assertTrue(
            "and both are still SHOWN — a stage silently not syncing is worse than one that says so",
            recordedForSkew.failure != null && recordedForSkew.permanent
        )
    }

    @Test
    fun `a draft written before this field existed decodes as one only a person can clear`() {
        val fromDisk = StageSyncRecord(signature = "abc", failure = "the server refused this stage.", permanent = true)
        assertNull(fromDisk.skewRun)
        assertTrue(blocksRetry(fromDisk.permanent, fromDisk.skewRun))
    }
}
