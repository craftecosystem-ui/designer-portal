package com.designprototype.workshop.ui

import org.junit.Assert.assertEquals
import org.junit.Test

class WorkshopOptionsTest {

    @Test
    fun `a stored workshop the list does not hold keeps a row of its own`() {
        val options = designWorkshopOptions(rows = emptyList(), offPageId = "gone-from-this-page")

        assertEquals(1, options.size)
        assertEquals("gone-from-this-page", options.single().value)
        assertEquals("The design workshop already on this record", options.single().label)
    }
}
