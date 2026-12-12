package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.data.DwTier
import com.designprototype.workshop.data.EntityDto
import com.designprototype.workshop.data.FieldDto
import com.designprototype.workshop.data.SchemaResponse
import com.designprototype.workshop.data.StageDraft
import com.designprototype.workshop.data.StageDto
import com.designprototype.workshop.data.WorkshopDraft
import com.designprototype.workshop.report.Block
import com.designprototype.workshop.report.BulletListBlock
import com.designprototype.workshop.report.HeadingBlock
import com.designprototype.workshop.report.ImageRef
import com.designprototype.workshop.report.KeyValueBlock
import com.designprototype.workshop.report.MetricRowBlock
import com.designprototype.workshop.report.ParagraphBlock
import com.designprototype.workshop.report.ReportDocument
import com.designprototype.workshop.report.ReportMeta
import com.designprototype.workshop.report.ReportTemplate
import com.designprototype.workshop.report.ReportTheme
import com.designprototype.workshop.report.Run
import com.designprototype.workshop.report.TableBlock
import com.designprototype.workshop.report.TemplateSection
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ReportLossWarningsTest {

    private fun galleryField(key: String, label: String, tier: String = "BASIC") =
        FieldDto(key = key, label = label, type = "IMAGE_LIST", tier = tier, reportRole = "GALLERY")

    private fun attachmentField(
        key: String,
        label: String,
        type: String,
        tier: String = "BASIC",
        role: String = "KEY_VALUE",
    ) = FieldDto(key = key, label = label, type = type, tier = tier, reportRole = role)

    private fun ids(vararg values: String): JsonElement =
        JsonArray(values.map { JsonPrimitive(it) })

    private fun schemaOf(vararg stages: StageDto) =
        SchemaResponse(version = "test", stages = stages.toList())

    private fun singletonStage(number: Int, key: String, title: String, vararg fields: FieldDto) =
        StageDto(
            number = number, key = key, title = title,
            entities = listOf(
                EntityDto(
                    key = key.lowercase() + "Singleton", cardinality = "SINGLETON", title = title,
                    fields = fields.toList(),
                )
            )
        )

    private fun draftOf(vararg stages: Pair<String, StageDraft>) = WorkshopDraft(
        workshopId = "local-test",
        title = "Barpali cluster",
        stages = stages.toMap(),
    )

    private fun stageValues(stageKey: String, values: Map<String, JsonElement>) =
        stageKey to StageDraft(stageId = stageKey, values = values)

    private fun templateOf(
        vararg sections: TemplateSection,
        name: String = "Compact summary",
        maxTier: DwTier = DwTier.ADVANCED,
    ) = ReportTemplate(
        id = "TEST_TEMPLATE",
        name = name,
        description = "A template that exists to have a cap.",
        sections = sections.toList(),
        maxTier = maxTier,
    )

    private fun planFor(template: ReportTemplate) = ReportPlan(
        template = template,
        meta = ReportMeta(
            title = "Barpali cluster",
            templateId = template.id,
            templateName = template.name,
            generatedAt = "2026-02-10T09:00:00Z",
        ),
        theme = ReportTheme(),
        settings = emptyMap(),
        warnings = emptyList(),
    )

    private val everyImageResolves: (String) -> ImageRef? =
        { id -> ImageRef(source = "/dev/null/$id", widthPx = 800, heightPx = 600) }

    private val NEVER_CALLED = listOf("onReportLosses was never called")

    private fun build(
        schema: SchemaResponse,
        draft: WorkshopDraft,
        template: ReportTemplate,
        imageFor: (String) -> ImageRef? = everyImageResolves,
    ): Pair<ReportDocument, List<String>> {
        var notes: List<String> = NEVER_CALLED
        val document = buildWorkshopDocument(
            schema = schema,
            draft = draft,
            workshopId = draft.workshopId,
            templateId = template.id,
            warnings = emptyList(),
            accent = "",
            imageFor = imageFor,
            plan = planFor(template),
            generatedAt = "2026-02-10T09:00:00Z",
            onReportLosses = { it -> notes = it },
        )
        return document to notes
    }

    private fun runText(runs: List<Run>) = runs.joinToString("") { it.text }

    private fun textOf(block: Block): String = when (block) {
        is ParagraphBlock -> runText(block.runs)
        is HeadingBlock -> runText(block.runs)
        is BulletListBlock -> block.items.joinToString("\n") { runText(it) }
        is KeyValueBlock -> block.pairs.joinToString("\n") { (label, runs) -> "$label: ${runText(runs)}" }
        is TableBlock -> block.rows.joinToString("\n") { row -> row.joinToString(" | ") { runText(it) } }
        is MetricRowBlock -> block.metrics.joinToString("\n") { (label, value, unit) -> "$label: $value $unit".trim() }
        else -> ""
    }

    private fun printedText(document: ReportDocument): String =
        document.blocks.joinToString("\n") { textOf(it) }

    private fun cappedSingletonSchema() = schemaOf(
        singletonStage(
            13, "FINAL_PROTOTYPE_DOCUMENTATION", "Final prototype documentation",
            galleryField("photos", "Product photographs"),
        )
    )

    private fun fivePhotographs() = draftOf(
        stageValues(
            "FINAL_PROTOTYPE_DOCUMENTATION",
            mapOf("photos" to ids("m1", "m2", "m3", "m4", "m5")),
        )
    )

    @Test
    fun `photographs the cap kept out are counted, named and attributed to their stage`() {
        val (_, notes) = build(
            cappedSingletonSchema(),
            fivePhotographs(),
            templateOf(
                TemplateSection(stageKey = "FINAL_PROTOTYPE_DOCUMENTATION", maxPhotos = 2),
            ),
        )

        assertEquals(
            listOf(
                "3 photographs recorded in this workshop did not fit Compact summary's " +
                    "photograph cap and are not in this file — stage 13. Generate the report with " +
                    "a template that prints every photograph to include them."
            ),
            notes,
        )
    }

    @Test
    fun `both losses reach the caller in build_report's order and neither reaches the file`() {
        val schema = schemaOf(
            singletonStage(
                13, "FINAL_PROTOTYPE_DOCUMENTATION", "Final prototype documentation",
                galleryField("photos", "Product photographs"),
                attachmentField("spec", "Specification sheet", "FILE"),
            )
        )
        val draft = draftOf(
            stageValues(
                "FINAL_PROTOTYPE_DOCUMENTATION",
                mapOf("photos" to ids("m1", "m2", "m3"), "spec" to ids("f1")),
            )
        )

        val (document, notes) = build(
            schema, draft,
            templateOf(TemplateSection(stageKey = "FINAL_PROTOTYPE_DOCUMENTATION", maxPhotos = 1)),
        )

        assertEquals(2, notes.size)
        assertTrue(notes[0], notes[0].contains("photograph cap"))
        assertTrue(notes[1], notes[1].contains("named in this report but the"))

        val printed = printedText(document)
        assertTrue("the attachment is not named in the file:\n$printed", printed.contains("1 document attached"))
        assertFalse(printed.contains("send them alongside it"))
        assertFalse(printed.contains("did not fit"))
    }
}
