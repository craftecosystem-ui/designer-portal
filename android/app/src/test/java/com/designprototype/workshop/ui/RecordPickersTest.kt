package com.designprototype.workshop.ui

import com.designprototype.workshop.data.ArtisanDto
import com.designprototype.workshop.data.CraftDto
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Test

class RecordPickersTest {

    private fun craft(id: String, name: String) = CraftDto(id = id, name = name)

    private fun artisan(
        id: String,
        name: String,
        craftId: String? = null,
        place: String = "Bagru",
        craft: CraftDto? = null,
    ) = ArtisanDto(id = id, name = name, place = place, status = "APPROVED", craftId = craftId, craft = craft)

    @Test
    fun `an English name that differs opens DIVORCED and is never overwritten`() {
        assertFalse(englishNameMirrorArmed("Chhapa", "Block-printing stamp"))
    }

    private val block = craft("c-block", "Block Printing")
    private val bandhani = craft("c-bandhani", "Bandhani")
    private val roster = listOf(
        artisan("a-1", "Ram Kumar", craftId = "c-block"),
        artisan("a-2", "Sita Devi", craftId = "c-bandhani"),
        artisan("a-3", "Mohan Lal", craftId = null),
    )

    @Test
    fun `deselecting a craft drops only the artisans of that craft`() {
        val dropped = craftsChangeClearsArtisans(
            nextCraftIds = listOf("c-bandhani"),
            removedCraftIds = listOf("c-block"),
            artisanIds = listOf("a-1", "a-2"),
            artisans = roster,
        )
        assertEquals(listOf("a-1"), dropped)
    }

    @Test
    fun `an artisan this form cannot see is never dropped`() {
        val dropped =
            craftsChangeClearsArtisans(listOf("c-bandhani"), listOf("c-block"), listOf("a-off-page"), roster)
        assertEquals(emptyList<String>(), dropped)
    }

    @Test
    fun `the record's own scalar leads and its link rows follow`() {
        assertEquals(listOf("a1", "a5", "a9"), initialLinkIds(listOf("a5", "a9"), "a1"))
    }

    @Test
    fun `merging drops what the sheet unticked and keeps what it could not see`() {
        val merged = mergeSelection(
            current = listOf("a", "off-page", "b"),
            next = setOf("a"),
            optionIds = listOf("a", "b"),
        )
        assertEquals(listOf("a", "off-page"), merged)
    }
}
