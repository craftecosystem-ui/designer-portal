package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DwCustomSectionsTest {

    private fun field(
        key: String,
        label: String = key,
        type: String = "TEXT",
        required: Boolean = false,
        retired: Boolean = false,
        sortOrder: Int = 0,
    ) = DwCustomFieldDto(
        id = "id-$key", key = key, label = label, type = type,
        required = required, retired = retired, sortOrder = sortOrder,
    )

    private fun cacheOf(vararg sections: DwCustomSectionDto) = DwCustomCache(
        workshopId = "w1", customSchemaVersion = "v1", sections = sections.toList(), complete = true,
    )

    @Test
    fun `a null cache resolves to UNKNOWN and never to NONE_DEFINED`() {
        assertEquals(DwCustomCopy.UNKNOWN, dwCustomCopy(null))
        assertFalse(null.isHeld)
        assertTrue(DwCustomCache(workshopId = "w1", complete = true).isHeld)
    }

    @Test
    fun `every field of a retired section is forced retired`() {
        val cache = cacheOf(
            DwCustomSectionDto(
                key = "gone", stageKey = "A", retired = true,
                fields = listOf(field("a"), field("b", retired = true)),
            )
        )
        val section = sectionsForStage(cache, "A").single()
        assertTrue(section.fields.all { it.retired })
        assertTrue("a retired section offers nothing", liveCustomFields(section).isEmpty())
        assertEquals(listOf("a", "b"), customFieldsForStage(cache, "A").map { it.key })
    }

    @Test
    fun `two sections declaring one key share a single slot, and the live one wins it`() {
        val cache = cacheOf(
            DwCustomSectionDto(
                key = "old", stageKey = "A", sortOrder = 0,
                fields = listOf(field("looms", label = "How many looms?", retired = true)),
            ),
            DwCustomSectionDto(
                key = "new", stageKey = "A", sortOrder = 1,
                fields = listOf(field("looms", label = "Looms in working order")),
            ),
        )
        val flat = customFieldsForStage(cache, "A")
        assertEquals(listOf("looms"), flat.map { it.key })
        assertEquals("Looms in working order", flat.single().label)
        assertFalse("the live question is the one counted and coerced against", flat.single().retired)
        assertEquals(2, customStageBlocks(cache, "A").size)
    }
}
