package com.designprototype.workshop.data

import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonArray
import kotlinx.serialization.json.add
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DwSubmissionReadinessTest {

    private val workshopId = "cmspecworkshop00000000001"

    private val registry = SchemaResponse(
        version = "spec",
        enums = mapOf(
            "REPORT_TEMPLATE" to listOf(
                EnumOption(value = "DCH_STANDARD", label = "DCH standard workshop report"),
                EnumOption(value = "PHOTO_CATALOGUE", label = "Photo catalogue"),
            )
        ),
        stages = listOf(
            StageDto(
                number = 1, key = "SETUP", title = "Workshop setup",
                entities = listOf(
                    EntityDto(
                        key = "workshopSetup", name = "DwWorkshopSetup", cardinality = "SINGLETON",
                        title = "Workshop setup",
                        fields = listOf(
                            FieldDto(key = "craftName", label = "Craft name", type = "TEXT", tier = "BASIC", required = true),
                            FieldDto(key = "venue", label = "Venue", type = "TEXT", tier = "BASIC", required = true),
                            FieldDto(key = "weather", label = "Weather", type = "TEXT", tier = "STANDARD", required = false),
                            FieldDto(
                                key = "oldCode", label = "Old code", type = "TEXT", tier = "BASIC",
                                required = true, deprecated = true,
                            ),
                        ),
                    )
                ),
            ),
            StageDto(
                number = 13, key = "PROTOTYPE", title = "Prototype development",
                entities = listOf(
                    EntityDto(
                        key = "prototype", name = "DwPrototype", cardinality = "COLLECTION",
                        title = "Prototypes", labelField = "name",
                        fields = listOf(
                            FieldDto(key = "name", label = "Prototype name", type = "TEXT", tier = "BASIC", required = true),
                            FieldDto(key = "material", label = "Material", type = "TEXT", tier = "BASIC", required = true),
                            FieldDto(key = "photo", label = "Photograph", type = "IMAGE", tier = "STANDARD", required = false),
                            FieldDto(
                                key = "photoCaption", label = "Photograph caption", type = "TEXT",
                                tier = "BASIC", required = true, captionFor = "photo",
                            ),
                        ),
                    )
                ),
            ),
            StageDto(
                number = 20, key = "REPORT_GENERATION", title = "Report Generation & Submission",
                entities = listOf(
                    EntityDto(
                        key = "reportSettings", name = "DwReportSettings", cardinality = "SINGLETON",
                        title = "Report settings",
                        fields = listOf(
                            FieldDto(
                                key = "templateId", label = "Report template", type = "ENUM",
                                tier = "BASIC", required = true, enumName = "REPORT_TEMPLATE",
                            ),
                            FieldDto(
                                key = "excludedStages", label = "Stages to leave out", type = "TAGS",
                                tier = "STANDARD", required = false,
                            ),
                        ),
                    )
                ),
            ),
        ),
    )

    private fun stage(
        stageKey: String,
        singleton: Map<String, JsonElement> = emptyMap(),
        rows: List<DraftRow> = emptyList(),
    ) = StageDraft(stageId = stageKey, values = singleton, rows = rows)

    private fun row(entityKey: String, rowKey: String, values: Map<String, JsonElement>) =
        DraftRow(id = dwRowId(entityKey, rowKey), values = values)

    private fun draftWith(vararg stages: StageDraft) =
        WorkshopDraft(workshopId = workshopId, stages = stages.associateBy { it.stageId })

    private fun text(value: String): JsonElement = JsonPrimitive(value)

    private val draft = draftWith(
        stage("SETUP", singleton = mapOf("craftName" to text("Sambalpuri bandha"))),
        stage(
            "PROTOTYPE",
            rows = listOf(
                row("prototype", "proto-1", mapOf("name" to text("Phoda kumbha table runner"))),
                row(
                    "prototype", "proto-2",
                    mapOf("name" to text("Saptapar stole"), "material" to text("Tussar silk")),
                ),
            ),
        ),
        stage("REPORT_GENERATION", singleton = mapOf("templateId" to text("DCH_STANDARD"))),
    )

    private val readiness = DwSubmissionReadiness.assess(registry, draft, workshopId)

    private fun labels(): List<String> = readiness.blocking.map { it.label }

    @Test
    fun `an unfilled required field blocks and an unfilled optional one does not`() {
        assertTrue(labels().contains("Venue"))
        assertFalse(labels().contains("Weather"))
        assertTrue(readiness.advisory.map { it.stageKey }.contains("SETUP"))
    }

    @Test
    fun `the report screen reaches the same two checks assess computes, entry for entry`() {
        val exporting = draftWith(
            stage("SETUP", singleton = mapOf("craftName" to text("Sambalpuri bandha"))),
            stage(
                "REPORT_GENERATION",
                singleton = mapOf(
                    "templateId" to text("MINISTRY_2031"),
                    "excludedStages" to buildJsonArray { add("SETUP") },
                ),
            ),
        )

        val direct = DwSubmissionReadiness.reportChecks(
            registry, exporting, workshopId, computeWorkshopCompleteness(registry, exporting, null),
        )
        val throughAssess = DwSubmissionReadiness.assess(registry, exporting, workshopId).checks

        assertEquals(
            "the report screen must be able to state both without assembling a readiness result",
            listOf("template-unknown", "stage-excluded:SETUP"),
            direct.map { it.id },
        )
        assertEquals(
            "one question, one answer: the export screen and the stage index must not drift",
            throughAssess.map { it.id to it.detail },
            direct.map { it.id to it.detail },
        )
    }

    @Test
    fun `the blocking list agrees with the scorer, entry for entry`() {
        val drafts = linkedMapOf<String, WorkshopDraft?>(
            "the half-filled fixture" to draft,
            "an untouched workshop" to draftWith(),
            "a workshop with no draft on this device" to null,
            "stage 1 only" to draftWith(stage("SETUP", singleton = mapOf("craftName" to text("Sambalpuri bandha")))),
            "a finished workshop" to draftWith(
                stage(
                    "SETUP",
                    singleton = mapOf("craftName" to text("Sambalpuri bandha"), "venue" to text("Barpali")),
                ),
                stage("REPORT_GENERATION", singleton = mapOf("templateId" to text("DCH_STANDARD"))),
            ),
        )

        for ((name, candidate) in drafts) {
            val scores = computeWorkshopCompleteness(registry, candidate)
            val fromScorer = scores.flatMap { score -> score.missing.map { "${score.stageKey}:$it" } }
            val assessed = DwSubmissionReadiness.assess(registry, candidate, workshopId)
            val fromReadiness = assessed.blocking.map { "${it.stageKey}:${it.label}" }

            assertEquals(
                "$name: the blocking list is the scorer's `missing`, in its order",
                fromScorer,
                fromReadiness,
            )
            assertEquals(
                "$name: submittability follows the scorer",
                fromScorer.isEmpty(),
                assessed.isSubmittable,
            )
            assertEquals("$name: filled count", scores.sumOf { it.requiredFilled }, assessed.requiredFilled)
            assertEquals("$name: required total", scores.sumOf { it.requiredTotal }, assessed.requiredTotal)
        }
    }
}
