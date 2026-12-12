package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.data.EntityDto
import com.designprototype.workshop.data.FieldDto
import com.designprototype.workshop.data.SchemaResponse
import com.designprototype.workshop.data.StageDraft
import com.designprototype.workshop.data.StageDto
import com.designprototype.workshop.data.WorkshopDraft
import com.designprototype.workshop.report.Block
import com.designprototype.workshop.report.HeadingBlock
import com.designprototype.workshop.report.ImageGridBlock
import com.designprototype.workshop.report.ImageRef
import com.designprototype.workshop.report.KeyValueBlock
import com.designprototype.workshop.report.ParagraphBlock
import com.designprototype.workshop.report.ReportDocument
import com.designprototype.workshop.report.Run
import com.designprototype.workshop.report.TableBlock
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonArray
import org.junit.Assert.assertTrue
import org.junit.Test

class ReportUnresolvedMediaTest {

    private fun photoSchema() = SchemaResponse(
        version = "test",
        stages = listOf(
            StageDto(
                number = 16, key = "FINAL_PROTOTYPE_DOCUMENTATION", title = "Final products",
                entities = listOf(
                    EntityDto(
                        key = "finalProduct", cardinality = "SINGLETON", title = "Final product",
                        fields = listOf(
                            FieldDto(key = "name", label = "Name", type = "TEXT", reportRole = "KEY_VALUE"),
                            FieldDto(
                                key = "photos", label = "Photographs", type = "IMAGE_LIST",
                                reportRole = "GALLERY", tier = "BASIC",
                            ),
                        ),
                    )
                ),
            ),
            StageDto(
                number = 20, key = "REPORT_GENERATION", title = "Report generation",
                entities = listOf(
                    EntityDto(
                        key = "reportSettings", cardinality = "SINGLETON", title = "Report settings",
                        fields = listOf(
                            FieldDto(key = "reportTitle", label = "Report title", type = "TEXT"),
                        ),
                    )
                ),
            ),
        ),
    )

    private fun downloadedDraft() = WorkshopDraft(
        workshopId = "local-test",
        title = "Barpali cluster",
        stages = mapOf(
            "FINAL_PROTOTYPE_DOCUMENTATION" to StageDraft(
                stageId = "FINAL_PROTOTYPE_DOCUMENTATION",
                values = mapOf(
                    "name" to JsonPrimitive("Bandha table runner"),
                    "photos" to buildJsonArray {
                        add(JsonPrimitive("srv-media-1"))
                        add(JsonPrimitive("srv-media-2"))
                        add(JsonPrimitive("srv-media-2"))
                        add(JsonPrimitive("srv-media-3"))
                    },
                ),
            ),
        ),
    )

    private fun build(
        templateId: String,
        draft: WorkshopDraft?,
        imageFor: (String) -> ImageRef? = { null },
        onUnresolvedMedia: (List<String>) -> Unit = {},
    ): ReportDocument = buildWorkshopDocument(
        schema = photoSchema(),
        draft = draft,
        workshopId = draft?.workshopId ?: "local-test",
        templateId = templateId,
        warnings = emptyList(),
        accent = "",
        imageFor = imageFor,
        generatedAt = "2026-08-15T09:30:00Z",
        onUnresolvedMedia = onUnresolvedMedia,
    )

    private fun runText(runs: List<Run>) = runs.joinToString("") { it.text }

    private fun textOf(block: Block): String = when (block) {
        is ParagraphBlock -> runText(block.runs)
        is HeadingBlock -> runText(block.runs)
        is KeyValueBlock -> block.pairs.joinToString("\n") { (label, runs) -> "$label: ${runText(runs)}" }
        is TableBlock -> block.rows.joinToString("\n") { row -> row.joinToString(" | ") { runText(it) } }
        else -> ""
    }

    private fun printedText(document: ReportDocument): String =
        document.blocks.joinToString("\n") { textOf(it) }

    @Test
    fun `the photographic record annexure keeps its heading and states what is missing`() {
        val document = build("DETAILED_TECHNICAL", downloadedDraft())

        val headings = document.blocks.filterIsInstance<HeadingBlock>().map { runText(it.runs) }
        assertTrue(
            "the whole annexure — heading, plates and contents entry — used to vanish:\n$headings",
            headings.any { it.contains("Photographic record") },
        )
        assertTrue(
            "the section must say why it has no plates:\n${printedText(document)}",
            printedText(document).contains("3 photographs referenced by this workshop"),
        )
        assertTrue(
            "and must not print an empty grid",
            document.blocks.filterIsInstance<ImageGridBlock>().isEmpty(),
        )
    }
}
