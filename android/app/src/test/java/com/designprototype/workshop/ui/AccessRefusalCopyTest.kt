package com.designprototype.workshop.ui

import com.designprototype.workshop.data.AccessRefusal
import com.designprototype.workshop.data.accessRefusal
import okhttp3.Headers
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test
import retrofit2.HttpException
import retrofit2.Response
import java.io.IOException
import java.net.UnknownHostException

class AccessRefusalCopyTest {

    private fun refusal(code: Int, accessStatus: String?): HttpException {
        val headers = if (accessStatus == null) {
            Headers.headersOf()
        } else {
            Headers.headersOf("X-Access-Status", accessStatus)
        }
        return HttpException(
            Response.error<Any>(
                "{\"detail\":\"whatever the server wrote\"}"
                    .toResponseBody("application/json".toMediaTypeOrNull()),
                okhttp3.Response.Builder()
                    .code(code)
                    .message("refused")
                    .protocol(okhttp3.Protocol.HTTP_1_1)
                    .headers(headers)
                    .request(okhttp3.Request.Builder().url("http://localhost/api/auth/login").build())
                    .build()
            )
        )
    }

    @Test
    fun `every refusal the server can send is its own answer`() {
        assertEquals(AccessRefusal.PENDING, refusal(403, "PENDING").accessRefusal())
        assertEquals(AccessRefusal.REJECTED, refusal(403, "REJECTED").accessRefusal())
        assertEquals(AccessRefusal.SUSPENDED, refusal(403, "SUSPENDED").accessRefusal())
        assertEquals(AccessRefusal.DESIGNER_SUSPENDED, refusal(403, "DESIGNER_SUSPENDED").accessRefusal())
        assertEquals(AccessRefusal.QUEUE_FULL, refusal(503, "NOT_RECORDED").accessRefusal())
    }

    @Test
    fun `a wrong password is a wrong password and is never an account refusal`() {
        assertEquals(AccessRefusal.BAD_CREDENTIAL, refusal(401, null).accessRefusal())
        assertNull(accessRefusalChrome(AccessRefusal.BAD_CREDENTIAL))
    }

    @Test
    fun `no signal is not a refusal`() {
        assertEquals(AccessRefusal.NOT_REFUSED, UnknownHostException("api").accessRefusal())
        assertEquals(AccessRefusal.NOT_REFUSED, IOException("closed").accessRefusal())
        assertEquals(AccessRefusal.NOT_REFUSED, refusal(500, null).accessRefusal())
    }
}
