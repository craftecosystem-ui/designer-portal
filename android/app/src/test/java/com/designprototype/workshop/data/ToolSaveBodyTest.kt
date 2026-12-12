package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Test

class ToolSaveBodyTest {

    private val agraInlay = "craft-agra-marble-inlay"

    private val fahim = ArtisanDto(id = "art-fahim", name = "Fahim", place = "Agra", status = "APPROVED", craftId = agraInlay)

    private val moinKhan = ArtisanDto(id = "art-moin", name = "Moin Khan", place = "Agra", status = "APPROVED", craftId = agraInlay)

    private val coldCatalogue = emptyList<CraftDto>()

    private fun carriedPrefillCraftName(): String? = null

    private fun incidentForm() = ToolFormFields(
        toolkitName = "Chisel set",
        craftName = carriedPrefillCraftName().orEmpty(),
        artisanName = "Fahim",
        place = "Agra",
        craftIds = listOf(agraInlay),
        artisanIds = listOf(fahim.id, moinKhan.id),
    )

    private fun String?.isBlankName(): Boolean = this != null && this.isBlank()

    @Test
    fun `a tool saved after save-and-add-another with a cold craft catalogue never sends a blank craft name`() {
        val body = toolCreateBody(incidentForm(), crafts = coldCatalogue, artisans = listOf(fahim, moinKhan))

        assertFalse(
            "0.0.2 sent craftName = craftName.trim(), which was \"\" here, and the server answered 422 five times",
            body.craftName.isBlankName(),
        )
        assertFalse(body.artisanName.isBlankName())
        assertFalse(body.place.isBlankName())
        assertEquals(listOf(agraInlay), body.craftIds)
        assertEquals(listOf(fahim.id, moinKhan.id), body.artisanIds)
        assertEquals(agraInlay, body.craftId)
    }

    @Test
    fun `optional tool text is left out when blank, never sent as an empty string`() {
        val body = toolCreateBody(
            incidentForm().copy(localName = " ", englishName = "", material = "  ", remarks = "", suggestions = " "),
            crafts = coldCatalogue,
            artisans = listOf(fahim, moinKhan),
        )
        assertNull(body.localName)
        assertNull(body.englishName)
        assertNull(body.material)
        assertNull(body.remarks)
        assertNull(body.suggestionsForToolImprovement)
        assertEquals("Chisel set", body.toolkitName)
    }

    @Test
    fun `a product carried in with only a craft id never sends a blank craft name`() {
        val body = productCreateBody(
            ProductFormFields(
                productName = "Inlay coaster",
                craftName = "",
                artisanName = "Fahim",
                place = "Agra",
                craftId = agraInlay,
                artisanId = fahim.id,
            ),
            crafts = coldCatalogue,
            artisans = listOf(fahim),
        )
        assertFalse(body.craftName.isBlankName())
        assertFalse(body.artisanName.isBlankName())
        assertFalse(body.place.isBlankName())
        assertEquals(agraInlay, body.craftId)
        assertEquals(fahim.id, body.artisanId)
    }
}
