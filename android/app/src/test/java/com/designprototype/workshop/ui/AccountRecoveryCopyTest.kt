package com.designprototype.workshop.ui

import com.designprototype.workshop.data.AccessRosterCreateBody
import com.designprototype.workshop.data.FirstPasswordProof
import com.designprototype.workshop.data.OidcLoginRequest
import com.designprototype.workshop.data.UserDto
import com.designprototype.workshop.data.accountHasPassword
import com.designprototype.workshop.data.firstPasswordRequest
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class AccountRecoveryCopyTest {
    private val wire = Json { ignoreUnknownKeys = true; explicitNulls = false }

    private fun user(
        provider: String? = "LOCAL",
        passwordSetAt: String? = null,
        hasPassword: Boolean? = null,
    ) = UserDto(
        id = "u1",
        email = "asha@example.org",
        name = "Asha",
        role = "RESEARCHER",
        authProvider = provider,
        passwordSetAt = passwordSetAt,
        hasPassword = hasPassword,
    )

    @Test
    fun `the server's hasPassword wins whenever it is sent`() {
        assertTrue(accountHasPassword(user(provider = "GOOGLE", hasPassword = true)))
        assertFalse(accountHasPassword(user(provider = "LOCAL", passwordSetAt = "2026-01-01", hasPassword = false)))
    }

    @Test
    fun `the access body carries no password keys for a provider sign-in`() {
        val provider = wire.encodeToString(AccessRosterCreateBody(email = "a@b.org"))
        assertFalse(provider.contains("password"))
        assertFalse(provider.contains("mustChangePassword"))
        val withPassword = wire.encodeToString(
            AccessRosterCreateBody(email = "a@b.org", password = "long enough", mustChangePassword = true)
        )
        assertTrue(withPassword.contains("\"password\":\"long enough\""))
        assertTrue(withPassword.contains("\"mustChangePassword\":true"))
    }

    @Test
    fun `a first password carries a fresh Google proof as the sign-in does`() {
        val body = wire.encodeToString(firstPasswordRequest("long enough", " ", FirstPasswordProof.Google("id-token")))
        assertEquals("{\"newPassword\":\"long enough\",\"googleIdToken\":\"id-token\"}", body)
    }

    @Test
    fun `a first password carries a Microsoft or Yahoo code with its verifier, redirect and nonce`() {
        val proof = FirstPasswordProof.Oidc(
            OidcLoginRequest(
                oidcProvider = "MICROSOFT",
                oidcCode = "c",
                oidcCodeVerifier = "v",
                oidcRedirectUri = "r",
                oidcNonce = "n",
            )
        )
        val body = wire.encodeToString(firstPasswordRequest("long enough", "123456", proof))
        assertTrue(body.contains("\"twoFactorCode\":\"123456\""))
        assertTrue(body.contains("\"oidcProvider\":\"MICROSOFT\""))
        assertTrue(body.contains("\"oidcCodeVerifier\":\"v\""))
        assertTrue(body.contains("\"oidcNonce\":\"n\""))
        assertFalse(body.contains("googleIdToken"))
    }
}
