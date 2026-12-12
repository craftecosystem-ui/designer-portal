package com.designprototype.workshop.data

import com.designprototype.workshop.data.IdentityCardText.RecognisedLine
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class IdentityCardTextTest {

    private fun read(vararg lines: String) =
        IdentityCardText.read(lines.map { RecognisedLine(it) })

    @Test
    fun `the number as the card prints it, grouped in fours`() {
        val reading = read("Government of India", "2345 6789 0124", "MALE / पुरुष")
        assertEquals(listOf("234567890124"), reading.aadhaar)
        assertEquals(0, reading.rejectedAadhaarCount)
    }

    @Test
    fun `the sixteen-digit VID beside the number yields nothing at all`() {
        val reading = read("VID : 2345 6789 0124 5678")
        assertEquals(emptyList<String>(), reading.aadhaar)
        assertEquals(0, reading.rejectedAadhaarCount)
    }

    @Test
    fun `devanagari numerals are not digits here, and do not crash`() {
        val reading = read("१२३४ ५६७८ ९०१२", "２３４５６７８９０１２４")
        assertEquals(emptyList<String>(), reading.aadhaar)
        assertEquals(0, reading.rejectedAadhaarCount)
    }

    @Test
    fun `everything offered would also satisfy the validator the form applies`() {
        read("2345 6789 0124", "345678901238", "876543210988").aadhaar.forEach { value ->
            assertEquals(null, ArtisanIdentity.aadhaarError(value))
        }
    }
}
