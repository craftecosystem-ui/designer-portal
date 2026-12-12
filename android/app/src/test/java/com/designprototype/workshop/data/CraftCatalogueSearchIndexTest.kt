package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Test

class CraftCatalogueSearchIndexTest {
    private val body: String = javaClass.getResourceAsStream("/craft-catalogue.json")!!.bufferedReader().readText()
    private val catalogue: CraftCatalogue = CraftCatalogueCache.parse(body)!!

    @Test
    fun `a new catalogue is indexed afresh`() {
        val ajrakh = catalogue.crafts.first { it.name == "Kutch Ajrakh" }
        assertEquals(emptyList<String>(), CraftCatalogueCache.search(catalogue, "qwxyz renamed").map { it.id })
        val renamed = catalogue.copy(crafts = catalogue.crafts.map { if (it.id == ajrakh.id) it.copy(name = "Qwxyz Renamed") else it })
        assertEquals(listOf(ajrakh.id), CraftCatalogueCache.search(renamed, "qwxyz renamed").map { it.id })
    }
}
