package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.data.DwCustomCache
import com.designprototype.workshop.data.DwCustomFieldDto
import com.designprototype.workshop.data.DwCustomOptionDto
import com.designprototype.workshop.data.DwCustomSectionDto
import com.designprototype.workshop.data.EntityDto
import com.designprototype.workshop.data.FieldDto
import com.designprototype.workshop.data.SchemaResponse
import com.designprototype.workshop.data.StageDraft
import com.designprototype.workshop.data.StageDto
import com.designprototype.workshop.data.WorkshopDraft
import com.designprototype.workshop.data.customSectionsForReport
import com.designprototype.workshop.report.Block
import com.designprototype.workshop.report.BulletListBlock
import com.designprototype.workshop.report.HeadingBlock
import com.designprototype.workshop.report.KeyValueBlock
import com.designprototype.workshop.report.ParagraphBlock
import com.designprototype.workshop.report.ReportRecord
import com.designprototype.workshop.report.ReportTheme
import com.designprototype.workshop.report.Run
import com.designprototype.workshop.report.SpecialSection
import com.designprototype.workshop.report.TableBlock
import com.designprototype.workshop.report.TemplateSection
import com.designprototype.workshop.report.applyReportSettings
import com.designprototype.workshop.report.reportMetaFor
import com.designprototype.workshop.report.reportTemplate
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonPrimitive
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ReportCustomSectionTest {

    private val stage = StageDto(
        number = 5,
        key = "TRADITIONAL_PROCESS_BASELINE",
        title = "Traditional process baseline",
        entities = listOf(
            EntityDto(
                key = "traditionalProcess", cardinality = "SINGLETON", title = "Traditional process",
                fields = listOf(FieldDto(key = "currentProblems", label = "Current problems", type = "TEXT")),
            ),
        ),
    )

    private val sketches = StageDto(
        number = 11, key = "SKETCH_DEVELOPMENT", title = "Sketch development",
        entities = listOf(
            EntityDto(
                key = "sketch", cardinality = "COLLECTION", title = "Sketch",
                fields = listOf(FieldDto(key = "name", label = "Name", type = "TEXT")),
            ),
        ),
    )

    private val schema = SchemaResponse(version = "test", stages = listOf(stage, sketches))

    private fun definition(vararg sections: DwCustomSectionDto) = DwCustomCache(
        workshopId = "w1", customSchemaVersion = "d1", complete = true, sections = sections.toList(),
    )

    private val loomAudit = DwCustomSectionDto(
        id = "sec1", key = "loomAudit", stageKey = stage.key, title = "Loom audit",
        description = "Questions this cluster asked that the standard form does not.",
        fields = listOf(
            DwCustomFieldDto(
                id = "f1", key = "loomsWorking", label = "Looms in working order", type = "INT",
                tier = "BASIC", required = true, unit = "looms",
            ),
            DwCustomFieldDto(
                id = "f2", key = "warpMaterial", label = "Warp material", type = "ENUM",
                options = listOf(DwCustomOptionDto("COTTON", "Cotton")), sortOrder = 1,
            ),
        ),
    )

    private fun draftWith(custom: Map<String, JsonElement>) = WorkshopDraft(
        workshopId = "w1",
        stages = mapOf(
            stage.key to StageDraft(
                stageId = stage.key, title = stage.title, order = 5,
                values = mapOf("currentProblems" to JsonPrimitive("Slow warping")),
                custom = custom,
            ),
        ),
    )

    private fun planFor(
        custom: DwCustomCache?,
        draft: WorkshopDraft?,
        settings: Map<String, JsonElement>? = null,
        vararg sections: TemplateSection,
    ): ReportPlan {
        val base = reportTemplate("DCH_STANDARD").copy(
            sections = sections.toList(), numberHeadings = false, showEmptyNote = false,
        )
        val template = applyReportSettings(
            base,
            settings,
            customSections = customSectionsForReport(custom) { stageKey ->
                draft?.stages?.get(stageKey)?.custom.orEmpty()
            },
        )
        return ReportPlan(
            template = template,
            meta = reportMetaFor(ReportRecord(id = "w1", title = "T"), "DCH_STANDARD", null, ""),
            theme = ReportTheme(),
            settings = settings.orEmpty(),
            warnings = emptyList(),
        )
    }

    private fun runText(runs: List<Run>) = runs.joinToString("") { it.text }

    private fun textOf(blocks: List<Block>): String = blocks.joinToString("\n") { block ->
        when (block) {
            is HeadingBlock -> runText(block.runs)
            is ParagraphBlock -> runText(block.runs)
            is KeyValueBlock -> block.pairs.joinToString("\n") { (label, runs) -> "$label: ${runText(runs)}" }
            is BulletListBlock -> block.items.joinToString("\n") { runText(it) }
            is TableBlock -> block.rows.joinToString("\n") { row -> row.joinToString(" | ") { runText(it) } }
            else -> ""
        }
    }

    private fun document(
        draft: WorkshopDraft?,
        custom: DwCustomCache?,
        stageKey: String = stage.key,
        settings: Map<String, JsonElement>? = null,
        sections: List<TemplateSection> = listOf(TemplateSection(stageKey = stageKey)),
    ) = buildWorkshopDocument(
        schema = schema,
        draft = draft,
        workshopId = "w1",
        templateId = "DCH_STANDARD",
        warnings = emptyList(),
        accent = "",
        imageFor = { null },
        plan = planFor(custom, draft, settings, *sections.toTypedArray()),
        customSections = custom,
    )

    @Test
    fun `a designer's own question and its answer reach the document`() {
        val text = textOf(
            document(
                draftWith(mapOf("loomsWorking" to JsonPrimitive(12), "warpMaterial" to JsonPrimitive("COTTON"))),
                definition(loomAudit),
            ).blocks
        )
        assertTrue("the section heading: $text", text.contains("Loom audit"))
        assertTrue("the question", text.contains("Looms in working order"))
        assertTrue("the answer", text.contains("12"))
        assertTrue("the enum label rather than the token", text.contains("Cotton"))
        assertTrue("the unit, as the office's copy prints it: $text", text.contains("12 looms"))
    }

    @Test
    fun `a collections-only stage whose only answers are custom is still printed`() {
        val sketchAudit = DwCustomSectionDto(
            id = "sec2", key = "sketchAudit", stageKey = sketches.key, title = "Sketch audit",
            fields = listOf(DwCustomFieldDto(id = "f", key = "sheets", label = "Sheets used", type = "INT")),
        )
        val draft = WorkshopDraft(
            workshopId = "w1",
            stages = mapOf(
                sketches.key to StageDraft(
                    stageId = sketches.key, title = sketches.title, order = 11,
                    custom = mapOf("sheets" to JsonPrimitive(9)),
                ),
            ),
        )
        val text = textOf(document(draft, definition(sketchAudit), stageKey = sketches.key).blocks)
        assertTrue(
            "the designer's block prints even though the stage section is legitimately dropped: $text",
            text.contains("Sketch audit"),
        )
        assertTrue(text.contains("Sheets used"))
        assertTrue(text.contains("9"))
        assertFalse("the stage's own section must not print: $text", text.contains("Sketch development"))
    }

    @Test
    fun `a retired question's answer is printed and marked as no longer asked`() {
        val superseded = loomAudit.copy(
            fields = loomAudit.fields + DwCustomFieldDto(
                id = "f0", key = "looms", label = "How many looms?", type = "INT",
                retired = true, supersededById = "f1", sortOrder = 2,
            ),
        )
        val text = textOf(
            document(
                draftWith(mapOf("loomsWorking" to JsonPrimitive(12), "looms" to JsonPrimitive(9))),
                definition(superseded),
            ).blocks
        )
        assertTrue("the old answer survives: $text", text.contains("How many looms?"))
        assertTrue(text.contains("no longer asks"))
    }

    @Test
    fun `a section whose stage the template never prints becomes a back annexure`() {
        val blocks = document(
            draftWith(mapOf("loomsWorking" to JsonPrimitive(12))),
            definition(loomAudit),
            sections = listOf(
                TemplateSection(stageKey = sketches.key),
                TemplateSection(special = SpecialSection.COMPLETENESS),
            ),
        ).blocks
        val text = textOf(blocks)
        assertTrue(
            "the designer's section has its own heading: $text",
            blocks.filterIsInstance<HeadingBlock>().any { runText(it.runs).contains("Loom audit") },
        )
        assertTrue("and the answer under it: $text", text.contains("Looms in working order: 12 looms"))
    }
}
