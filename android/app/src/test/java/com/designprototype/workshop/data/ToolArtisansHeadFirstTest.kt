package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Test

class ToolArtisansHeadFirstTest {
    private fun artisan(id: String, name: String) = ArtisanDto(id = id, name = name, place = "Moradabad", status = "APPROVED")

    private val fahim = artisan("a-fahim", "Fahim")
    private val moin = artisan("a-moin", "Moin Khan")

    private val grinder = ToolDetailDto(
        id = "cmwekvo2d03omcbtag53r4g2x",
        toolkitName = "Grinder",
        artisanId = "a-fahim",
        artisanName = "Fahim",
        place = "Moradabad",
        artisanLinks = listOf(ToolArtisanLinkDto("a-moin", moin), ToolArtisanLinkDto("a-fahim", fahim)),
    )

    @Test
    fun aHeadOutsideTheLinksLeadsAndABlankHeadNameIsTakenFromItsLink() {
        val rafiq = grinder.copy(artisanId = "a-rafiq", artisanName = "Rafiq")
        assertEquals(listOf("Rafiq", "Moin Khan", "Fahim"), rafiq.toolArtisanList())
        assertEquals(listOf("a-rafiq", "a-moin", "a-fahim"), rafiq.toolArtisanIds())
        val blank = grinder.copy(artisanName = "")
        assertEquals(listOf("Fahim", "Moin Khan"), blank.toolArtisanList())
        val solo = ToolDetailDto(id = "t2", toolkitName = "Mallet", artisanId = "a1", artisanName = "Kamla Devi")
        assertEquals("Artisan", solo.toolArtisanLabel())
        assertEquals("Mallet · Kamla Devi", solo.toolRowLabel())
    }
}
