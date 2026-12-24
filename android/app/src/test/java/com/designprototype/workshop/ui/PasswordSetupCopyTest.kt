package com.designprototype.workshop.ui

import com.designprototype.workshop.data.UserDto
import okhttp3.Headers
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import retrofit2.HttpException
import retrofit2.Response
import java.io.IOException

class PasswordSetupCopyTest {

    private fun user(mustChange: Boolean?): UserDto = UserDto(
        id = "u1",
        email = "designer@example.org",
        name = "A Designer",
        role = "DESIGNER",
        mustChangePassword = mustChange
    )

    @Test
    fun `an account whose password an administrator typed is gated`() {
        assertTrue(mustChangePasswordBlocks(user(true)))
    }

    @Test
    fun `an account that chose its own password is not`() {
        assertFalse(mustChangePasswordBlocks(user(false)))
    }

    @Test
    fun `a whole pasted link yields the token`() {
        assertEquals(
            "abc.def",
            passwordLinkToken("https://portal.example.org/set-password?token=abc.def")
        )
    }

    @Test
    fun `only an https link to the web app's set-password path is an administrator's link`() {
        assertTrue(isSetPasswordLinkAddress("https", "designer-repository.vercel.app", "/set-password"))
        assertTrue(isSetPasswordLinkAddress("HTTPS", "Designer-Repository.vercel.app", "/set-password/"))
        assertFalse(isSetPasswordLinkAddress("content", "designer-repository.vercel.app", "/set-password"))
        assertFalse(isSetPasswordLinkAddress("http", "designer-repository.vercel.app", "/set-password"))
        assertFalse(isSetPasswordLinkAddress("https", "evil.example.org", "/set-password"))
        assertFalse(isSetPasswordLinkAddress("https", "designer-repository.vercel.app.evil.org", "/set-password"))
        assertFalse(isSetPasswordLinkAddress("https", "designer-repository.vercel.app", "/set-password-x"))
        assertFalse(isSetPasswordLinkAddress("content", "media", "/external/downloads/form.dpwq"))
        assertFalse(isSetPasswordLinkAddress(null, null, null))
    }

    @Test
    fun `a mismatched repeat is caught here, because the server never sees it`() {
        assertEquals(
            "The two passwords do not match.",
            newPasswordRefusal(next = "brand-new-1", confirm = "brand-new-2", current = "temporary-1")
        )
    }

    private fun answered(code: Int, vararg headers: String): HttpException = HttpException(
        Response.error<Any>(
            "{\"detail\":\"whatever the server wrote\"}".toResponseBody("application/json".toMediaTypeOrNull()),
            okhttp3.Response.Builder()
                .code(code)
                .message("refused")
                .protocol(okhttp3.Protocol.HTTP_1_1)
                .headers(Headers.headersOf(*headers))
                .request(okhttp3.Request.Builder().url("http://localhost/api/auth/change-password").build())
                .build()
        )
    )

    @Test
    fun `no answer, a 5xx or a plain 401 settles nothing`() {
        assertFalse(changePasswordOutcomeKnown(IOException("timeout")))
        assertFalse(changePasswordOutcomeKnown(IOException()))
        listOf(500, 502, 503, 504).forEach { status ->
            assertFalse("HTTP $status", changePasswordOutcomeKnown(answered(status)))
        }
        assertFalse("a plain 401", changePasswordOutcomeKnown(answered(401)))
    }
}
