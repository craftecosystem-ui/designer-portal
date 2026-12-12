package com.designprototype.workshop.ui

import com.designprototype.workshop.data.serverDidNotAnswer
import com.designprototype.workshop.data.sessionExpired
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import retrofit2.HttpException
import retrofit2.Response
import java.io.IOException

class SmokeFixesFollowUpTest {

    private fun http(code: Int) = HttpException(Response.error<Any>(code, "".toResponseBody(null)))

    @Test
    fun `only no answer, a 5xx, a 408 or a 429 means the server is down`() {
        assertTrue(serverDidNotAnswer(IOException("timeout")))
        assertTrue(serverDidNotAnswer(http(503)))
        assertTrue(serverDidNotAnswer(http(408)))
        assertTrue(serverDidNotAnswer(http(429)))
        assertFalse(serverDidNotAnswer(http(401)))
        assertFalse(serverDidNotAnswer(http(409)))
        assertFalse(serverDidNotAnswer(IllegalStateException("bad presign")))
        assertTrue(sessionExpired(http(401)))
        assertFalse(sessionExpired(http(503)))
    }
}
