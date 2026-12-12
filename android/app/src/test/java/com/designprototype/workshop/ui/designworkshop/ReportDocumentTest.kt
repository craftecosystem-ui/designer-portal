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
import com.designprototype.workshop.report.KeyValueBlock
import com.designprototype.workshop.report.ParagraphBlock
import com.designprototype.workshop.report.ReportDocument
import com.designprototype.workshop.report.Run
import com.designprototype.workshop.report.TableBlock
import kotlinx.serialization.json.JsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ReportDocumentTest {

    private fun textField(key: String, label: String, role: String = "KEY_VALUE") = FieldDto(
        key = key, label = label, type = "TEXT", reportRole = role
    )

    private fun refField(key: String, label: String, model: String, role: String) = FieldDto(
        key = key, label = label, type = "REF", refModel = model, reportRole = role
    )

    private fun schemaOf(vararg stages: StageDto) = SchemaResponse(version = "test", stages = stages.toList())

    private fun build(schema: SchemaResponse, draft: WorkshopDraft): ReportDocument =
        buildWorkshopDocument(
            schema = schema,
            draft = draft,
            workshopId = draft.workshopId,
            templateId = "DCH_STANDARD",
            templateName = "DCH standard",
            warnings = emptyList(),
            accent = "",
            imageFor = { null },
        )

    private fun runText(runs: List<Run>) = runs.joinToString("") { it.text }

    private fun printedText(document: ReportDocument): String =
        document.blocks.joinToString("\n") { textOf(it) }

    private fun textOf(block: Block): String = when (block) {
        is ParagraphBlock -> runText(block.runs)
        is HeadingBlock -> runText(block.runs)
        is BulletListBlock -> block.items.joinToString("\n") { runText(it) }
        is KeyValueBlock -> block.pairs.joinToString("\n") { (label, runs) -> "$label: ${runText(runs)}" }
        is TableBlock -> block.rows.joinToString("\n") { row -> row.joinToString(" | ") { runText(it) } }
        else -> ""
    }

    private fun tables(document: ReportDocument) = document.blocks.filterIsInstance<TableBlock>()

    private fun costSheetSchema() = schemaOf(
        StageDto(
            number = 16, key = "FINAL_PRODUCTS", title = "Final products",
            entities = listOf(
                EntityDto(
                    key = "finalProduct", cardinality = "COLLECTION", title = "Final product",
                    labelField = "name",
                    fields = listOf(textField("name", "Product name", role = "TABLE_COLUMN"))
                )
            )
        ),
        StageDto(
            number = 17, key = "COSTING", title = "Costing",
            entities = listOf(
                EntityDto(
                    key = "costSheet", cardinality = "COLLECTION", title = "Cost sheet",
                    labelField = "productRef",
                    fields = listOf(
                        refField("productRef", "Product", "DwFinalProduct", "TABLE_COLUMN"),
                        textField("total", "Total", role = "TABLE_COLUMN"),
                    )
                )
            )
        ),
    )

    @Test
    fun `a REF column prints the name of the record it points at, not its id`() {
        val productId = "cmsik2jg8000eh8xc1lcy661a"
        val draft = WorkshopDraft(
            workshopId = "local-test",
            stages = mapOf(
                "FINAL_PRODUCTS" to StageDraft(
                    stageId = "FINAL_PRODUCTS",
                    rows = listOf(
                        DraftRow(
                            id = "finalProduct#row-1",
                            values = mapOf(
                                "_entryId" to JsonPrimitive(productId),
                                "name" to JsonPrimitive("Bandha table runner"),
                            )
                        )
                    )
                ),
                "COSTING" to StageDraft(
                    stageId = "COSTING",
                    rows = listOf(
                        DraftRow(
                            id = "costSheet#row-1",
                            values = mapOf(
                                "productRef" to JsonPrimitive(productId),
                                "total" to JsonPrimitive("1250.00"),
                            )
                        )
                    )
                ),
            )
        )

        val document = build(costSheetSchema(), draft)
        val printed = printedText(document)

        assertTrue("the cost sheet does not name its product:\n$printed", printed.contains("Bandha table runner"))
        assertFalse("the report printed a raw record id:\n$printed", printed.contains(productId))
    }

    @Test
    fun `a REF made offline resolves through the local row id the picker stored`() {
        val draft = WorkshopDraft(
            workshopId = "local-test",
            stages = mapOf(
                "FINAL_PRODUCTS" to StageDraft(
                    stageId = "FINAL_PRODUCTS",
                    rows = listOf(
                        DraftRow(
                            id = "finalProduct#kzzq1p8n4m2wd7xr",
                            values = mapOf("name" to JsonPrimitive("Sambalpuri stole"))
                        )
                    )
                ),
                "COSTING" to StageDraft(
                    stageId = "COSTING",
                    rows = listOf(
                        DraftRow(
                            id = "costSheet#row-1",
                            values = mapOf("productRef" to JsonPrimitive("kzzq1p8n4m2wd7xr"))
                        )
                    )
                ),
            )
        )

        val printed = printedText(build(costSheetSchema(), draft))
        assertTrue("the offline reference did not resolve:\n$printed", printed.contains("Sambalpuri stole"))
        assertFalse(printed.contains("kzzq1p8n4m2wd7xr"))
    }

    @Test
    fun `two rows referring to each other do not overflow the stack`() {
        val schema = schemaOf(
            StageDto(
                number = 16, key = "FINAL_PRODUCTS", title = "Final products",
                entities = listOf(
                    EntityDto(
                        key = "finalProduct", cardinality = "COLLECTION", title = "Final product",
                        labelField = "twinRef",
                        fields = listOf(
                            refField("twinRef", "Twin", "DwFinalProduct", "TABLE_COLUMN"),
                            textField("note", "Note", role = "TABLE_COLUMN"),
                        )
                    )
                )
            )
        )
        val draft = WorkshopDraft(
            workshopId = "local-test",
            stages = mapOf(
                "FINAL_PRODUCTS" to StageDraft(
                    stageId = "FINAL_PRODUCTS",
                    rows = listOf(
                        DraftRow(
                            id = "finalProduct#a",
                            values = mapOf("_entryId" to JsonPrimitive("aaa"), "twinRef" to JsonPrimitive("bbb"))
                        ),
                        DraftRow(
                            id = "finalProduct#b",
                            values = mapOf("_entryId" to JsonPrimitive("bbb"), "twinRef" to JsonPrimitive("aaa"))
                        ),
                    )
                )
            )
        )

        val document = build(schema, draft)
        assertEquals(1, tables(document).size)
    }
}
