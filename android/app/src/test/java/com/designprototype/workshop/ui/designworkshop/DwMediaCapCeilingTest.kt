package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.data.DW_DEFAULT_MAX_ITEMS
import com.designprototype.workshop.data.DwPhotoIntake
import com.designprototype.workshop.data.SchemaResponse
import com.designprototype.workshop.data.dwEffectiveMaxItems
import com.designprototype.workshop.data.liveFields
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class DwMediaCapCeilingTest {

    private fun refs(count: Int): JsonElement =
        JsonArray((1..count).map { JsonPrimitive("m$it") })

    @Test
    fun `the photo intake append stops at the ceiling, declared or defaulted`() {
        val full = refs(DW_DEFAULT_MAX_ITEMS)
        assertFalse(DwPhotoIntake.mediaRefFits(full, "m201", multiple = true))
        assertEquals(
            DW_DEFAULT_MAX_ITEMS,
            (DwPhotoIntake.appendMediaRef(full, "m201", multiple = true) as JsonArray).size
        )
        val nearlyFull = refs(DW_DEFAULT_MAX_ITEMS - 1)
        assertTrue(DwPhotoIntake.mediaRefFits(nearlyFull, "m200", multiple = true))
        assertEquals(
            DW_DEFAULT_MAX_ITEMS,
            (DwPhotoIntake.appendMediaRef(nearlyFull, "m200", multiple = true) as JsonArray).size
        )

        val twenty = refs(20)
        assertFalse(DwPhotoIntake.mediaRefFits(twenty, "m21", multiple = true, maxItems = 20))
        assertEquals(
            twenty,
            DwPhotoIntake.appendMediaRef(twenty, "m21", multiple = true, maxItems = 20)
        )
        assertEquals(
            21,
            (DwPhotoIntake.appendMediaRef(twenty, "m21", multiple = true) as JsonArray).size
        )
    }
}
