package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.data.DraftMedia
import com.designprototype.workshop.data.DraftRow
import com.designprototype.workshop.data.DwFieldType
import com.designprototype.workshop.data.EntityDto
import com.designprototype.workshop.data.FieldDto
import com.designprototype.workshop.data.SchemaResponse
import com.designprototype.workshop.data.StageBucketDto
import com.designprototype.workshop.data.StageDraft
import com.designprototype.workshop.data.StageListDto
import com.designprototype.workshop.data.WorkshopDraft
import com.designprototype.workshop.data.collections
import com.designprototype.workshop.data.dwRowId
import com.designprototype.workshop.data.liveFields
import com.designprototype.workshop.data.singleton
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class ReportSourceShippedRegistryTest {

    private val json = Json { ignoreUnknownKeys = true; isLenient = true; coerceInputValues = true }

    private fun repoFile(vararg relative: String): File {
        var dir: File? = File(".").absoluteFile
        while (dir != null) {
            for (path in relative) {
                val candidate = File(dir, path)
                if (candidate.isFile) return candidate
            }
            dir = dir.parentFile
        }
        throw AssertionError("none of ${relative.toList()} found from ${File(".").absolutePath}")
    }

    private val schema: SchemaResponse = json.decodeFromString(
        SchemaResponse.serializer(),
        repoFile(
            "src/main/assets/design-workshop-schema.json",
            "app/src/main/assets/design-workshop-schema.json",
            "android/app/src/main/assets/design-workshop-schema.json",
        ).readText()
    )

    private fun valueFor(field: FieldDto, seed: String): JsonElement? = when (DwFieldType.of(field.type)) {
        DwFieldType.TEXT, DwFieldType.LONG_TEXT, DwFieldType.RICH_TEXT, DwFieldType.PHONE,
        DwFieldType.EMAIL, DwFieldType.URL, DwFieldType.TIME ->
            JsonPrimitive("${field.label} — $seed")
        DwFieldType.INT -> JsonPrimitive(7)
        DwFieldType.DECIMAL, DwFieldType.MONEY -> JsonPrimitive("1650.00")
        DwFieldType.PERCENT -> JsonPrimitive(42)
        DwFieldType.DATE -> JsonPrimitive("2026-02-10")
        DwFieldType.BOOL -> JsonPrimitive(true)
        DwFieldType.ENUM -> field.options.firstOrNull()?.let { JsonPrimitive(it.value) }
        else -> null
    }

    private fun singletonOf(entity: EntityDto, seed: String): JsonObject = JsonObject(
        entity.liveFields.mapNotNull { field -> valueFor(field, seed)?.let { field.key to it } }.toMap()
    )

    private fun rowsOf(entity: EntityDto, count: Int): List<JsonObject> = (1..count).map { index ->
        JsonObject(
            entity.liveFields
                .mapNotNull { field -> valueFor(field, "row $index")?.let { field.key to it } }
                .toMap()
                .plus("_entryId" to JsonPrimitive("${entity.key}-entry-$index"))
                .plus("_ordinal" to JsonPrimitive(index))
        )
    }

    private fun serverAnswer(rowsPerCollection: Int = 4): StageListDto = StageListDto(
        stages = schema.stages.associate { stage ->
            stage.key to StageBucketDto(
                singleton = stage.singleton?.let { singletonOf(it, stage.title) } ?: JsonObject(emptyMap()),
                collections = stage.collections.associate { it.key to rowsOf(it, rowsPerCollection) },
            )
        }
    )

    private fun sourceFor(
        local: WorkshopDraft?,
        remoteId: String? = WORKSHOP_ID,
        answer: StageListDto? = serverAnswer(),
    ) = reportSourceFor(
        schema = schema,
        workshopId = WORKSHOP_ID,
        local = local,
        remoteId = remoteId,
        remote = answer,
    )

    @Test
    fun `not one stage this device holds work for is altered by the merge`() {
        val dirty = schema.stages.associate { stage ->
            stage.key to StageDraft(
                stageId = stage.key,
                title = stage.title,
                order = stage.number,
                values = mapOf("__unsynced" to JsonPrimitive("typed at the loom, never sent")),
                rows = listOf(
                    DraftRow(
                        id = dwRowId(stage.collections.firstOrNull()?.key ?: "row", "local-1"),
                        values = mapOf("name" to JsonPrimitive("courtyard row")),
                    )
                ),
                mediaIds = listOf("media-${stage.number}"),
                notes = "written with no signal",
                completedAt = "2026-02-09T18:00:00Z",
                emptiedEntities = listOf("costSheet"),
                stageSeen = false,
            )
        }
        val onDevice = WorkshopDraft(
            workshopId = WORKSHOP_ID,
            title = "Barpali cluster",
            remoteId = WORKSHOP_ID,
            stages = dirty,
            media = listOf(DraftMedia(id = "media-1", relativePath = "media/a.jpg")),
        )

        val source = sourceFor(onDevice)
        val merged = source.draft!!

        assertEquals("every stage must come back exactly as the device held it", dirty, merged.stages)
        assertTrue("and none of them may be reported as filled from the server", source.filledFromServer.isEmpty())
        assertEquals(schema.stages.size, source.keptFromDevice.size)

        assertEquals(onDevice.media, merged.media)
        assertEquals(onDevice.title, merged.title)
        assertEquals(onDevice.remoteId, merged.remoteId)
        assertEquals(onDevice.sync, merged.sync)
    }

    @Test
    fun `a collection emptied on this device is not read back in from the server`() {
        val emptiedHere = StageDraft(
            stageId = "COSTING_MARKET_LINKAGE",
            emptiedEntities = listOf("costSheet"),
        )
        val onDevice = WorkshopDraft(
            workshopId = WORKSHOP_ID,
            remoteId = WORKSHOP_ID,
            stages = mapOf("COSTING_MARKET_LINKAGE" to emptiedHere),
        )

        val merged = sourceFor(onDevice).draft!!.stages.getValue("COSTING_MARKET_LINKAGE")
        assertTrue(
            "the deleted cost sheets must not come back",
            merged.rows.none { it.id.substringBefore('#') == "costSheet" },
        )
        assertEquals(4, merged.rows.count { it.id.substringBefore('#') == "costMaterialLine" })
        assertEquals(4, merged.rows.count { it.id.substringBefore('#') == "buyerLink" })
        assertEquals("the record of the deletion travels on", listOf("costSheet"), merged.emptiedEntities)
    }

    private companion object {
        const val WORKSHOP_ID = "22222222-2222-4222-8222-222222222222"
    }
}
