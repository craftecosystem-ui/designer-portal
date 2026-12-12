package com.designprototype.workshop.ui

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test
import java.time.LocalDate

class RecordDerivationTest {

    private val today = LocalDate.of(2026, 8, 23)

    @Test
    fun `a date one day ahead derives nothing, not zero`() {
        assertNull(deriveExperienceYears(LocalDate.of(2026, 8, 24), today))
        assertNull(deriveAgeYears(LocalDate.of(2026, 8, 24), today))
    }

    @Test
    fun `the day before an anniversary is still the lower year`() {
        assertEquals(31, deriveExperienceYears(LocalDate.of(1994, 8, 24), today))
        assertEquals(32, deriveExperienceYears(LocalDate.of(1994, 8, 23), today))
    }

    @Test
    fun `a leap day is read the way the server reads it`() {
        assertEquals(25, deriveAgeYears(LocalDate.of(2000, 2, 29), LocalDate.of(2026, 2, 28)))
        assertEquals(26, deriveAgeYears(LocalDate.of(2000, 2, 29), LocalDate.of(2026, 3, 1)))
    }
}
