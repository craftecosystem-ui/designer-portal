package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.data.DraftRow
import com.designprototype.workshop.data.EntityDto
import com.designprototype.workshop.data.FieldDto
import com.designprototype.workshop.data.SchemaResponse
import com.designprototype.workshop.data.StageDraft
import com.designprototype.workshop.data.StageDto
import com.designprototype.workshop.data.WorkshopDraft
import com.designprototype.workshop.report.Block
import com.designprototype.workshop.report.BulletListBlock
import com.designprototype.workshop.report.HeadingBlock
import com.designprototype.workshop.report.ImageBlock
import com.designprototype.workshop.report.ImageGridBlock
import com.designprototype.workshop.report.ImageRef
import com.designprototype.workshop.report.KeyValueBlock
import com.designprototype.workshop.report.MetricRowBlock
import com.designprototype.workshop.report.ParagraphBlock
import com.designprototype.workshop.report.ReportDocument
import com.designprototype.workshop.report.Run
import com.designprototype.workshop.report.TableBlock
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put
import kotlinx.serialization.json.putJsonArray
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ReportEntityParityTest {

    private fun richField(key: String, label: String, role: String, required: Boolean = false) =
        FieldDto(key = key, label = label, type = "RICH_TEXT", reportRole = role, required = required)

    private fun textField(key: String, label: String, role: String = "KEY_VALUE", required: Boolean = false) =
        FieldDto(key = key, label = label, type = "TEXT", reportRole = role, required = required)

    private fun metricField(key: String, label: String, unit: String = "") =
        FieldDto(key = key, label = label, type = "INT", reportRole = "METRIC", unit = unit)

    private fun rich(vararg blocks: Pair<String, String>): JsonElement = buildJsonObject {
        putJsonArray("blocks") {
            blocks.forEach { (kind, text) ->
                add(
                    buildJsonObject {
                        put("kind", kind)
                        putJsonArray("spans") { add(buildJsonObject { put("text", text) }) }
                    }
                )
            }
        }
    }

    private fun schemaOf(vararg stages: StageDto) =
        SchemaResponse(version = "test", stages = stages.toList())

    private fun draftOf(
        stageKey: String,
        values: Map<String, JsonElement> = emptyMap(),
        rows: List<DraftRow> = emptyList(),
        extra: Map<String, StageDraft> = emptyMap(),
    ) = WorkshopDraft(
        workshopId = "local-test",
        title = "Barpali cluster",
        stages = mapOf(stageKey to StageDraft(stageId = stageKey, values = values, rows = rows)) + extra,
    )

    private val everyImageResolves: (String) -> ImageRef? =
        { id -> ImageRef(source = "/dev/null/$id", widthPx = 800, heightPx = 600) }

    private fun build(
        schema: SchemaResponse,
        draft: WorkshopDraft,
        templateId: String = "DCH_STANDARD",
        imageFor: (String) -> ImageRef? = { null },
    ): ReportDocument = buildWorkshopDocument(
        schema = schema,
        draft = draft,
        workshopId = draft.workshopId,
        templateId = templateId,
        warnings = emptyList(),
        accent = "",
        imageFor = imageFor,
        generatedAt = "2026-02-10T09:00:00Z",
    )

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

    private fun shape(document: ReportDocument): List<String> =
        document.blocks.map { it::class.simpleName.orEmpty() }

    private fun sevenColumnSchema() = schemaOf(
        StageDto(
            number = 22, key = "FOLLOW_UP", title = "Follow up",
            entities = listOf(
                EntityDto(
                    key = "followUp", cardinality = "COLLECTION", title = "Follow up",
                    labelField = "product",
                    fields = (1..7).map { n ->
                        textField("col$n", "Column $n", role = "TABLE_COLUMN")
                    },
                )
            )
        )
    )

    private fun sevenColumnRow() = DraftRow(
        id = "followUp#row-1",
        values = (1..7).associate { n -> "col$n" to (JsonPrimitive("value $n") as JsonElement) },
    )

    @Test
    fun `the seventh column is carried under the row rather than dropped`() {
        val printed = printedText(
            build(sevenColumnSchema(), draftOf("FOLLOW_UP", rows = listOf(sevenColumnRow())))
        )

        assertTrue("the overflow column is missing from the file:\n$printed", printed.contains("Column 7: value 7"))
        assertFalse("a drawn column must not print twice:\n$printed", printed.contains("Column 1: value 1"))
    }

    @Test
    fun `a media TABLE_COLUMN prints as a photograph instead of vanishing`() {
        val schema = schemaOf(
            StageDto(
                number = 22, key = "FOLLOW_UP", title = "Follow up",
                entities = listOf(
                    EntityDto(
                        key = "followUp", cardinality = "COLLECTION", title = "Follow up",
                        labelField = "product",
                        fields = listOf(
                            textField("product", "Product", role = "TABLE_COLUMN"),
                            FieldDto(
                                key = "shot", label = "Shop shelf", type = "IMAGE",
                                reportRole = "TABLE_COLUMN",
                            ),
                        ),
                    )
                )
            )
        )
        val document = build(
            schema,
            draftOf(
                "FOLLOW_UP",
                rows = listOf(
                    DraftRow(
                        id = "followUp#row-1",
                        values = mapOf(
                            "product" to JsonPrimitive("Bandha runner"),
                            "shot" to JsonPrimitive("media-1"),
                        ),
                    )
                ),
            ),
            imageFor = everyImageResolves,
        )

        assertEquals(1, document.blocks.filterIsInstance<TableBlock>().single().columns.size)
        assertTrue(
            "the media column vanished from the document: ${shape(document)}",
            document.blocks.any { it is ImageBlock || it is ImageGridBlock },
        )
    }

    @Test
    fun `no answer is lost by any of the five changes`() {
        val schema = schemaOf(
            StageDto(
                number = 6, key = "EXISTING_PRODUCTS_BASELINE", title = "Baseline",
                entities = listOf(
                    EntityDto(
                        key = "baseline", cardinality = "SINGLETON", title = "Baseline",
                        fields = listOf(
                            richField("background", "Background", "NARRATIVE"),
                            richField("gaps", "Gaps", "BULLETS"),
                            metricField("looms", "Looms"),
                            textField("village", "Village"),
                            textField("block", "Block", role = "COVER_FIELD"),
                            textField("district", "District", role = "TABLE_COLUMN"),
                            textField("unknownRole", "Something new", role = "SOMETHING_THE_SERVER_ADDED"),
                            textField("hidden", "Internal", role = "HIDDEN"),
                        ),
                    )
                )
            )
        )
        val printed = printedText(
            build(
                schema,
                draftOf(
                    "EXISTING_PRODUCTS_BASELINE",
                    values = mapOf(
                        "background" to rich("PARAGRAPH" to "Fourteen households."),
                        "gaps" to rich("BULLET_ITEM" to "No dye vat"),
                        "looms" to JsonPrimitive(14),
                        "village" to JsonPrimitive("Barpali"),
                        "block" to JsonPrimitive("Bargarh"),
                        "district" to JsonPrimitive("Bargarh district"),
                        "unknownRole" to JsonPrimitive("a role this build has never heard of"),
                        "hidden" to JsonPrimitive("never printed"),
                    ),
                ),
            )
        )

        listOf(
            "Fourteen households.", "No dye vat", "Barpali", "Bargarh", "Bargarh district", "Looms: 14",
            "a role this build has never heard of",
        ).forEach { expected ->
            assertTrue("'$expected' did not reach the file:\n$printed", printed.contains(expected))
        }
        assertFalse("a HIDDEN field must never print:\n$printed", printed.contains("never printed"))
    }
}
