package com.designprototype.workshop.ui

import org.junit.Assert.assertEquals
import org.junit.Test

class DimensionUnitsTest {

    private val table = listOf(
        Triple("1", "2.54", "0.39"),
        Triple("2.54", "6.45", "1"),
        Triple("1.005", "2.55", "0.4"),
    )

    @Test
    fun `every row of the cross-surface table converts to the exact string the browser produces`() {
        table.forEach { (input, cm, inches) ->
            assertEquals("inches→cm for “$input”", cm, cmTextFromInches(input))
            assertEquals("cm→inches for “$input”", inches, inchesTextFromCm(input))
        }
    }
}
