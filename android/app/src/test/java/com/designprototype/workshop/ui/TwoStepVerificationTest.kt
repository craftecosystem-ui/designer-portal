package com.designprototype.workshop.ui

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class TwoStepVerificationTest {

    @Test
    fun sixDigitsIsAnAuthenticatorCode() {
        assertEquals(TwoFactorCode.Kind.AUTHENTICATOR, TwoFactorCode.kindOf("123456"))
        assertEquals(TwoFactorCode.Kind.AUTHENTICATOR, TwoFactorCode.kindOf(" 123 456 "))
    }

    @Test
    fun eightLettersAndDigitsIsARecoveryCodeHoweverTyped() {
        assertEquals(TwoFactorCode.Kind.RECOVERY, TwoFactorCode.kindOf("ab2c-def3"))
        assertEquals(TwoFactorCode.Kind.RECOVERY, TwoFactorCode.kindOf("AB2CDEF3"))
        assertEquals(TwoFactorCode.Kind.RECOVERY, TwoFactorCode.kindOf("ab2c def3"))
    }

    @Test
    fun onlyATotpOtpauthUriIsHandedToAnAuthenticator() {
        val uri = "otpauth://totp/Design%20Prototype%20Workshop%3Ameera%40example.org?secret=JBSWY3DPEHPK3PXP&issuer=x"
        assertEquals(uri, TwoFactorCode.authenticatorUri(uri))
        assertEquals(uri, TwoFactorCode.authenticatorUri("  $uri\n"))
        assertNull(TwoFactorCode.authenticatorUri("otpauth://hotp/x?secret=A"))
        assertNull(TwoFactorCode.authenticatorUri("https://example.org/?secret=A"))
        assertNull(TwoFactorCode.authenticatorUri("intent://totp/x?secret=A"))
        assertNull(TwoFactorCode.authenticatorUri("otpauth://totp/no-secret"))
    }
}
