package com.designprototype.workshop.ui

import com.designprototype.workshop.data.SignInHint
import com.designprototype.workshop.data.UserDto
import com.designprototype.workshop.data.signInHint
import kotlinx.coroutines.runBlocking
import okhttp3.Headers
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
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

    private fun refusal(code: Int, hint: String?): HttpException {
        val headers = if (hint == null) Headers.headersOf() else Headers.headersOf("X-Sign-In-Hint", hint)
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
    fun `a parameter after the token is not swallowed into it`() {
        assertEquals(
            "abc.def",
            passwordLinkToken("https://portal.example.org/set-password?token=abc.def&from=email")
        )
        assertEquals(
            "abc.def",
            passwordLinkToken("https://portal.example.org/set-password?token=abc.def#top")
        )
    }

    @Test
    fun `the query form and the fragment form of one link give one token`() {
        val token = "eyJ1IjoidXNlci0xIn0.c2lnbmF0dXJl_-"
        val query = passwordLinkToken("https://designer-repository.vercel.app/set-password?token=$token")
        val fragment = passwordLinkToken("https://designer-repository.vercel.app/set-password#token=$token")
        assertEquals(token, query)
        assertEquals(query, fragment)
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
    fun `both hints are read off the header`() {
        assertEquals(SignInHint.AMBIGUOUS_IDENTIFIER, refusal(401, "AMBIGUOUS_IDENTIFIER").signInHint())
        assertEquals(SignInHint.PASSWORD_NOT_SET, refusal(401, "PASSWORD_NOT_SET").signInHint())
    }

    @Test
    fun `a mismatched repeat is caught here, because the server never sees it`() {
        assertEquals(
            "The two passwords do not match.",
            newPasswordRefusal(next = "brand-new-1", confirm = "brand-new-2", current = "temporary-1")
        )
    }

    @Test
    fun `the floor and the ceiling are the server's`() {
        assertEquals(200, MAX_PASSWORD_LENGTH)
        val floor = "a".repeat(MIN_PASSWORD_LENGTH)
        val ceiling = "a".repeat(MAX_PASSWORD_LENGTH)
        val over = "a".repeat(MAX_PASSWORD_LENGTH + 1)
        val under = "a".repeat(MIN_PASSWORD_LENGTH - 1)
        assertNull(newPasswordRefusal(next = floor, confirm = floor))
        assertNull(newPasswordRefusal(next = ceiling, confirm = ceiling))
        assertEquals(passwordRuleLine(), newPasswordRefusal(next = under, confirm = under))
        val tooLong = newPasswordRefusal(next = over, confirm = over)
        assertNotNull(tooLong)
        assertTrue("the sentence names the ceiling", tooLong!!.contains(MAX_PASSWORD_LENGTH.toString()))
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

    @Test
    fun `a probe that confirms the flag shows the usual words, online or not`() {
        val flagged = user(mustChange = true)
        assertEquals(
            PasswordGateAfterFailure.Stay(PASSWORD_CHANGE_NOT_SENT),
            runBlocking { passwordGateAfterFailure(IOException(), online = true) { flagged } }
        )
        assertEquals(
            PasswordGateAfterFailure.Stay(PASSWORD_CHANGE_NOT_SENT_OFFLINE),
            runBlocking { passwordGateAfterFailure(IOException(), online = false) { flagged } }
        )
    }
}
