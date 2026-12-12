package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.data.DraftRow
import com.designprototype.workshop.data.EntityDto
import com.designprototype.workshop.data.FieldDto
import com.designprototype.workshop.data.SchemaResponse
import com.designprototype.workshop.data.StageDraft
import com.designprototype.workshop.data.StageDto
import com.designprototype.workshop.data.WorkshopDraft
import com.designprototype.workshop.report.Block
import com.designprototype.workshop.report.HeadingBlock
import com.designprototype.workshop.report.KeyValueBlock
import com.designprototype.workshop.report.ParagraphBlock
import com.designprototype.workshop.report.ReportDocument
import com.designprototype.workshop.report.Run
import com.designprototype.workshop.report.TableBlock
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonPrimitive
import org.junit.Assert.assertTrue
import org.junit.Test

class ReportValueFormatTest {

    private fun field(
        key: String,
        label: String,
        type: String,
        unit: String = "",
        role: String = "KEY_VALUE",
        width: Float = 0f,
    ) = FieldDto(
        key = key, label = label, type = type, unit = unit, reportRole = role, columnWidthPct = width,
    )

    private val stage = StageDto(
        number = 3,
        key = "CLUSTER_CRAFT_BACKGROUND",
        title = "Cluster & craft background",
        entities = listOf(
            EntityDto(
                key = "background", cardinality = "SINGLETON", title = "Background",
                fields = listOf(
                    field("documentedOn", "Documented on", "DATE"),
                    field("age", "Age", "INT", unit = "years"),
                    field("lengthCm", "Length", "DECIMAL", unit = "cm"),
                    field("cost", "Cost", "MONEY", unit = "INR"),
                    field("looms", "Looms", "INT", unit = "looms"),
                    field("yieldPct", "Yield", "PERCENT"),
                    field("weight", "Weight", "DECIMAL", unit = "g"),
                ),
            ),
            EntityDto(
                key = "toolRow", cardinality = "COLLECTION", title = "Tools", labelField = "name",
                fields = listOf(
                    field("name", "Name", "TEXT", role = "TABLE_COLUMN"),
                    field("toolCost", "Cost", "MONEY", unit = "INR", role = "TABLE_COLUMN"),
                    field("lengthCm", "Length", "DECIMAL", unit = "cm", role = "TABLE_COLUMN"),
                ),
            ),
        ),
    )

    private val schema = SchemaResponse(version = "test", stages = listOf(stage))

    private fun draftOf(
        values: Map<String, JsonElement> = emptyMap(),
        rows: List<DraftRow> = emptyList(),
    ) = WorkshopDraft(
        workshopId = "local-test",
        title = "Barpali cluster",
        stages = mapOf(
            stage.key to StageDraft(stageId = stage.key, values = values, rows = rows)
        ),
    )

    private fun build(draft: WorkshopDraft): ReportDocument = buildWorkshopDocument(
        schema = schema,
        draft = draft,
        workshopId = draft.workshopId,
        templateId = "DCH_STANDARD",
        warnings = emptyList(),
        accent = "",
        imageFor = { null },
        generatedAt = "2031-03-04T09:00:00Z",
    )

    private fun runText(runs: List<Run>) = runs.joinToString("") { it.text }

    private fun textOf(block: Block): String = when (block) {
        is ParagraphBlock -> runText(block.runs)
        is HeadingBlock -> runText(block.runs)
        is KeyValueBlock -> block.pairs.joinToString("\n") { (label, runs) -> "$label: ${runText(runs)}" }
        is TableBlock -> block.rows.joinToString("\n") { row -> row.joinToString(" | ") { runText(it) } }
        else -> ""
    }

    private fun printed(values: Map<String, JsonElement>): String =
        build(draftOf(values)).blocks.joinToString("\n") { textOf(it) }

    @Test
    fun `an unparseable date is printed as it was stored`() {
        val text = printed(mapOf("documentedOn" to JsonPrimitive("last monsoon")))
        assertTrue(text.contains("Documented on: last monsoon"))
    }

    @Test
    fun `a negative amount keeps its sign outside the rupee`() {
        val text = printed(mapOf("cost" to JsonPrimitive("-1234567.5")))
        assertTrue(text.contains("Cost: -₹ 12,34,567.50"))
    }
}
