package com.designprototype.workshop.ui

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class OtpCodeTest {

    @Test
    fun typingDigitsFillsTheBoxesInOrderAndStopsAtSix() {
        var value = ""
        "4829137".forEach { digit -> value = OtpCode.accept(value, value + digit) }
        assertEquals("482913", value)
        assertTrue(OtpCode.isComplete(value))
    }

    @Test
    fun aPasteOfTheCodeFillsAllSixAndSeparatorsGo() {
        assertEquals("739104", OtpCode.accept("", "739104"))
        assertEquals("739104", OtpCode.accept("", "739 104"))
        assertEquals("739104", OtpCode.accept("", "739-104"))
        assertEquals("739104", OtpCode.accept("12", "Your code is 739104."))
        assertEquals("739104", OtpCode.accept("", "73910455"))
    }
}
