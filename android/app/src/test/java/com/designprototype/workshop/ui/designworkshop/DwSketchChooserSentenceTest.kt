package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.data.DesignWorkshopDto
import com.designprototype.workshop.data.DraftRow
import com.designprototype.workshop.data.EntityDto
import com.designprototype.workshop.data.FieldDto
import com.designprototype.workshop.data.StageDraft
import com.designprototype.workshop.data.StageDto
import com.designprototype.workshop.data.StagePush
import com.designprototype.workshop.data.StageSaveResultDto
import com.designprototype.workshop.data.dwRowId
import com.designprototype.workshop.data.entityKey
import com.designprototype.workshop.data.rowsFor
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.util.Locale

class DwSketchChooserSentenceTest {

    private fun row(id: String, vararg values: Pair<String, String>): DraftRow =
        DraftRow(
            id = id,
            values = values.associate { (key, value) -> key to JsonPrimitive(value) },
        )

    @Test
    fun `appending a row leaves every other fact about the stage exactly as it was`() {
        val spec = StageDto(number = 11, key = "SKETCH_DEVELOPMENT", title = "Sketch development")
        val existing = StageDraft(
            stageId = "SKETCH_DEVELOPMENT",
            title = "Sketch development",
            order = 11,
            values = mapOf("summary" to JsonPrimitive("two weeks of drawing")),
            custom = mapOf("ownQuestion" to JsonPrimitive("answered")),
            customSeen = true,
            rows = listOf(row("sketch#one"), row("prototypeStageLog#log")),
            mediaIds = listOf("m1"),
            stageSeen = true,
            emptiedEntities = listOf("sketchReview"),
            deletedRowKeys = listOf("sketch#gone"),
            notes = "a note",
        )
        val next = dwChooserAppendRow(spec, existing, dwChooserNewRow("sketch", "uuid-2"))

        assertEquals(existing.values, next.values)
        assertEquals(existing.custom, next.custom)
        assertTrue("authority earned by reading must not be dropped by an append", next.stageSeen)
        assertTrue(next.customSeen)
        assertEquals(existing.mediaIds, next.mediaIds)
        assertEquals("a deletion record is the only place a deletion exists", listOf("sketchReview"), next.emptiedEntities)
        assertEquals(listOf("sketch#gone"), next.deletedRowKeys)
        assertEquals("a note", next.notes)
        assertEquals(listOf("sketch#one", dwRowId("sketch", "uuid-2")), next.rowsFor("sketch").map { it.id })
        assertEquals(1, next.rowsFor("prototypeStageLog").size)
    }

    @Test
    fun `a stage seeded from nothing claims no reading of the repository`() {
        val spec = StageDto(
            number = 13,
            key = "PROTOTYPE_DEVELOPMENT",
            title = "Prototype development",
            entities = listOf(
                EntityDto(
                    key = "prototypePlan",
                    cardinality = "SINGLETON",
                    fields = listOf(
                        FieldDto(key = "brief", label = "Brief", required = true),
                        FieldDto(key = "aside", label = "Aside", required = false),
                    ),
                ),
            ),
        )
        val seeded = dwChooserAppendRow(spec, null, dwChooserNewRow("prototype", "uuid-3"))
        assertFalse("a seeded stage must never claim to have read the server's copy", seeded.stageSeen)
        assertEquals("PROTOTYPE_DEVELOPMENT", seeded.stageId)
        assertEquals(13, seeded.order)
        assertEquals("Prototype development", seeded.title)
        assertEquals(listOf("brief"), seeded.requiredKeys)
        assertEquals(1, seeded.rowsFor("prototype").size)
    }

    @Test
    fun `a media value takes the shape the registry declares, not the shape of the count`() {
        val rows = listOf(row("sketch#a"), row("sketch#b"))
        val asList = dwChooserWriteMedia(rows, "sketch#a", "turntablePhotos", listOf("m1"), asList = true)
        assertEquals(JsonArray(listOf(JsonPrimitive("m1"))), asList.first().values["turntablePhotos"])

        val asOne = dwChooserWriteMedia(rows, "sketch#a", "image", listOf("m1"), asList = false)
        assertEquals(JsonPrimitive("m1"), asOne.first().values["image"])
    }

    @Test
    fun `writing media touches only the named row`() {
        val rows = listOf(row("sketch#a", "image" to "old"), row("sketch#b", "image" to "keep"))
        val next = dwChooserWriteMedia(rows, "sketch#a", "image", listOf("new"), asList = false)
        assertEquals(JsonPrimitive("new"), next[0].values["image"])
        assertEquals(JsonPrimitive("keep"), next[1].values["image"])
    }

    @Test
    fun `replacing one entity's rows leaves the stage's other collections alone`() {
        val stage = StageDraft(
            stageId = "PROTOTYPE_DEVELOPMENT",
            rows = listOf(
                row("prototype#a"),
                row("prototypeStageLog#l1"),
                row("prototypeMaterial#m1"),
            ),
        )
        val next = dwChooserReplaceRows(stage, "prototype", listOf(row("prototype#a", "name" to "Stool")))
        assertEquals(1, next.rowsFor("prototypeStageLog").size)
        assertEquals(1, next.rowsFor("prototypeMaterial").size)
        assertEquals("Stool", dwChooserRowLabel(next.rowsFor("prototype").single(), 0))
    }
}
