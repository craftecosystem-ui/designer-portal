package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DwAsrRuntimeTest {

    private fun digest(of: Char) = of.toString().repeat(64)

    @Test
    fun `nothing verifies against a blank digest`() {
        assertEquals(DwAsrVerification.NO_PINNED_DIGEST, dwAsrVerify("", ""))
        assertEquals(DwAsrVerification.NO_PINNED_DIGEST, dwAsrVerify("   ", digest('a')))
        assertEquals(DwAsrVerification.MALFORMED, dwAsrVerify(digest('a'), ""))
    }

    @Test
    fun `only a full matching digest verifies, and case does not decide it`() {
        assertEquals(DwAsrVerification.VERIFIED, dwAsrVerify(digest('a'), digest('a')))
        assertEquals(DwAsrVerification.VERIFIED, dwAsrVerify(digest('a'), digest('A')))
        assertEquals(DwAsrVerification.VERIFIED, dwAsrVerify(digest('a'), "  ${digest('a')}\n"))
        assertEquals(DwAsrVerification.MISMATCH, dwAsrVerify(digest('a'), digest('b')))
    }

    @Test
    fun `a truncated or non-hex digest is malformed, never a match`() {
        assertEquals(DwAsrVerification.MALFORMED, dwAsrVerify(digest('a'), digest('a').take(63)))
        assertEquals(DwAsrVerification.MALFORMED, dwAsrVerify(digest('a').take(8), digest('a').take(8)))
        assertEquals(DwAsrVerification.MALFORMED, dwAsrVerify(digest('a'), "z".repeat(64)))
        assertFalse(dwAsrIsSha256(""))
        assertFalse(dwAsrIsSha256(digest('a') + "0"))
        assertTrue(dwAsrIsSha256(digest('a')))
    }
}
