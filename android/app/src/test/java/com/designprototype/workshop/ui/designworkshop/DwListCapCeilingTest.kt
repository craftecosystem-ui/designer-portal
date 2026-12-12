package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.data.DW_DEFAULT_MAX_ITEMS
import com.designprototype.workshop.data.EntityDto
import com.designprototype.workshop.data.FieldDto
import com.designprototype.workshop.data.SchemaResponse
import com.designprototype.workshop.data.StageDto
import com.designprototype.workshop.data.dwEffectiveMaxItems
import com.designprototype.workshop.data.liveFields
import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class DwListCapCeilingTest {

    @Test
    fun `growth stops at the ceiling and keeps the registry's order`() {
        val held = listOf("cotton", "silk")
        val kept = dwCapListGrowth(held, listOf("cotton", "silk", "jute"), ceiling = 2)
        assertEquals(held, kept)

        assertEquals(
            listOf("cotton", "jute"),
            dwCapListGrowth(listOf("cotton"), listOf("cotton", "jute", "wool"), ceiling = 2)
        )
        assertEquals(
            listOf("cotton", "jute"),
            dwCapListGrowth(listOf("cotton"), listOf("cotton", "jute"), ceiling = 2)
        )
    }

    @Test
    fun `a list already over its ceiling may still be shortened and rearranged`() {
        val held = listOf("a", "b", "c", "d", "e")
        assertEquals(
            listOf("a", "b", "c", "d"),
            dwCapListGrowth(held, listOf("a", "b", "c", "d"), ceiling = 3)
        )
        assertEquals(
            listOf("a", "b", "c", "d", "f"),
            dwCapListGrowth(held, listOf("a", "b", "c", "d", "f"), ceiling = 3)
        )
        assertEquals(held, dwCapListGrowth(held, held + "g", ceiling = 3))
    }
}
