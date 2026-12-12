package com.designprototype.workshop

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.designprototype.workshop.data.DraftRow
import com.designprototype.workshop.data.DwHeldState
import com.designprototype.workshop.data.DwSentEntry
import com.designprototype.workshop.data.DwStageRefusalRecord
import com.designprototype.workshop.data.EntityDto
import com.designprototype.workshop.data.FieldDto
import com.designprototype.workshop.data.SchemaResponse
import com.designprototype.workshop.data.StageBucketDto
import com.designprototype.workshop.data.StageDraft
import com.designprototype.workshop.data.StageDto
import com.designprototype.workshop.data.StageSyncRecord
import com.designprototype.workshop.data.WORKSHOP_DRAFT_SCHEMA_VERSION
import com.designprototype.workshop.data.WorkshopDraftStore
import com.designprototype.workshop.data.WorkshopSyncEngine
import com.designprototype.workshop.data.buildStageBody
import com.designprototype.workshop.data.dwFoldServerStage
import com.designprototype.workshop.data.dwRestoreStageRefusals
import com.designprototype.workshop.data.dwRowId
import com.designprototype.workshop.data.isAuthoritative
import com.designprototype.workshop.data.signatureOf
import kotlinx.coroutines.runBlocking
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File

@RunWith(AndroidJUnit4::class)
class DwStageAuthorityDeviceTest {

    private val context = InstrumentationRegistry.getInstrumentation().targetContext
    private val workshopId = "androidTest-authority"
    private val stageKey = "CLUSTER_PROFILE"

    private val spec = StageDto(
        number = 4,
        key = stageKey,
        title = "Cluster profile",
        entities = listOf(
            EntityDto(
                key = "clusterProfile", cardinality = "SINGLETON", title = "Cluster profile",
                fields = listOf(
                    FieldDto(key = "artisanHouseholds", label = "Artisan households", type = "INT"),
                    FieldDto(key = "loomsWorking", label = "Looms in working order", type = "INT"),
                )
            ),
            EntityDto(
                key = "tool", cardinality = "COLLECTION", title = "Tool",
                fields = listOf(FieldDto(key = "name", label = "Name", type = "TEXT"))
            ),
        )
    )

    private fun draftFile() = File(WorkshopDraftStore.workshopDir(context, workshopId), "draft.json")

    @Before
    fun clean() {
        WorkshopDraftStore.workshopDir(context, workshopId).deleteRecursively()
    }

    private fun writeShippedDraft() {
        val dir = WorkshopDraftStore.workshopDir(context, workshopId)
        dir.mkdirs()
        draftFile().writeText(
            """
            {
              "schemaVersion": 1,
              "workshopId": "$workshopId",
              "title": "Bagru, block printing",
              "templateId": "DCH_STANDARD",
              "stages": {
                "$stageKey": {
                  "stageId": "$stageKey",
                  "title": "Cluster profile",
                  "order": 4,
                  "values": { "artisanHouseholds": 412 },
                  "rows": [
                    { "id": "tool#t1", "values": { "name": "Charkha" } }
                  ],
                  "serverBaseline": true,
                  "emptiedEntities": ["tool"]
                }
              }
            }
            """.trimIndent()
        )
    }

    @Test
    fun a_draft_from_the_shipped_build_keeps_its_fieldwork_and_loses_only_the_claim() = runBlocking {
        writeShippedDraft()

        val loaded = WorkshopDraftStore.load(context, workshopId)
        assertNotNull("the shipped build's draft must still open at all", loaded)
        val stage = loaded!!.stages.getValue(stageKey)

        assertEquals(JsonPrimitive(412), stage.values["artisanHouseholds"])
        assertEquals(1, stage.rows.size)
        assertEquals(dwRowId("tool", "t1"), stage.rows.single().id)
        assertEquals("Bagru, block printing", loaded.title)

        assertFalse(
            "an unattributable claim of authority must not be carried across the rename",
            stage.stageSeen
        )

        assertEquals(listOf("tool"), stage.emptiedEntities)

        val body = buildStageBody(spec, stage, emptyMap(), isAuthoritative(stage, null)).body
        assertFalse(body.replaceCollections)
        assertTrue(body.entries.first { it.entityKey == "clusterProfile" }.merge)
        assertEquals(emptyList<String>(), body.emptiedEntities)
    }

    @Test
    fun the_ladder_stamps_the_new_version_on_the_document_it_rewrote() = runBlocking {
        writeShippedDraft()
        WorkshopDraftStore.load(context, workshopId)
        WorkshopDraftStore.updateBookkeeping(context, workshopId) { it }

        val onDisk = draftFile().readText()
        assertTrue(onDisk.contains("\"schemaVersion\":$WORKSHOP_DRAFT_SCHEMA_VERSION"))
        assertFalse("the old key is gone rather than left to confuse", onDisk.contains("serverBaseline"))
        assertTrue("and the fieldwork is still there", onDisk.contains("412"))
    }

    @Test
    fun a_stage_written_by_this_build_round_trips_its_reading_through_the_flash() = runBlocking {
        WorkshopDraftStore.updateStage(
            context, workshopId,
            StageDraft(
                stageId = stageKey,
                title = "Cluster profile",
                order = 4,
                values = mapOf("artisanHouseholds" to JsonPrimitive(412)),
                rows = listOf(DraftRow(id = dwRowId("tool", "t1"), values = mapOf("name" to JsonPrimitive("Charkha")))),
                stageSeen = true,
                customSeen = true,
            ),
        )
        val reloaded = WorkshopDraftStore.load(context, workshopId)!!.stages.getValue(stageKey)
        assertTrue(reloaded.stageSeen)
        assertTrue(reloaded.customSeen)
        assertTrue(buildStageBody(spec, reloaded, emptyMap(), isAuthoritative(reloaded, null)).body.replaceCollections)
    }
}
