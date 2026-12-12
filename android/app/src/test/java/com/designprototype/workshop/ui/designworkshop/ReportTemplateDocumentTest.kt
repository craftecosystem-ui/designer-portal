package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.data.DraftRow
import com.designprototype.workshop.data.DwCustomCache
import com.designprototype.workshop.data.DwCustomFieldDto
import com.designprototype.workshop.data.DwCustomSectionDto
import com.designprototype.workshop.data.EntityDto
import com.designprototype.workshop.data.FieldDto
import com.designprototype.workshop.data.SchemaResponse
import com.designprototype.workshop.data.StageDraft
import com.designprototype.workshop.data.StageDto
import com.designprototype.workshop.data.WorkshopDraft
import com.designprototype.workshop.report.Block
import com.designprototype.workshop.report.CoverBlock
import com.designprototype.workshop.report.HeadingBlock
import com.designprototype.workshop.report.ImageRef
import com.designprototype.workshop.report.KeyValueBlock
import com.designprototype.workshop.report.ParagraphBlock
import com.designprototype.workshop.report.ReportDocument
import com.designprototype.workshop.report.Run
import com.designprototype.workshop.report.SpecialSection
import com.designprototype.workshop.report.TableBlock
import com.designprototype.workshop.report.TemplateSection
import com.designprototype.workshop.report.UNSUPPORTED_SECTIONS
import com.designprototype.workshop.report.reportMetaFor
import com.designprototype.workshop.report.ReportRecord
import com.designprototype.workshop.report.ReportTheme
import com.designprototype.workshop.report.reportTemplate
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonPrimitive
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ReportTemplateDocumentTest {

    private fun text(key: String, label: String, role: String = "KEY_VALUE", tier: String = "BASIC") =
        FieldDto(key = key, label = label, type = "TEXT", reportRole = role, tier = tier)

    private fun singletonStage(number: Int, key: String, title: String, vararg fields: FieldDto) =
        StageDto(
            number = number, key = key, title = title,
            entities = listOf(
                EntityDto(
                    key = "${key.lowercase()}Entity", cardinality = "SINGLETON", title = title,
                    fields = fields.toList(),
                )
            ),
        )

    private fun draftOf(vararg stages: Pair<String, Map<String, JsonElement>>) = WorkshopDraft(
        workshopId = "local-test",
        title = "Barpali cluster",
        stages = stages.associate { (key, values) ->
            key to StageDraft(stageId = key, values = values)
        },
    )

    private fun build(
        schema: SchemaResponse,
        draft: WorkshopDraft?,
        templateId: String = "DCH_STANDARD",
        format: String = "DOCX",
        imageFor: (String) -> ImageRef? = { null },
    ): ReportDocument = buildWorkshopDocument(
        schema = schema,
        draft = draft,
        workshopId = draft?.workshopId ?: "local-test",
        templateId = templateId,
        warnings = emptyList(),
        accent = "",
        imageFor = imageFor,
        format = format,
        generatedAt = "2026-03-04T09:30:00Z",
    )

    private fun runText(runs: List<Run>) = runs.joinToString("") { it.text }

    private fun printedText(document: ReportDocument): String =
        document.blocks.joinToString("\n") { textOf(it) }

    private fun textOf(block: Block): String = when (block) {
        is ParagraphBlock -> runText(block.runs)
        is HeadingBlock -> runText(block.runs)
        is KeyValueBlock -> block.pairs.joinToString("\n") { (label, runs) -> "$label: ${runText(runs)}" }
        is TableBlock -> block.rows.joinToString("\n") { row -> row.joinToString(" | ") { runText(it) } }
        is CoverBlock -> (listOf(block.title, block.subtitle) + block.orgLines +
            block.infoRows.map { "${it.first}: ${it.second}" } + block.footerLines).joinToString("\n")
        else -> ""
    }

    @Test
    fun `a stage no template names is printed at the end and reported, never dropped`() {
        val schema = SchemaResponse(
            version = "test",
            stages = listOf(
                singletonStage(18, "WORKSHOP_OUTCOMES", "Workshop outcomes", text("result", "Result")),
                singletonStage(23, "CLUSTER_FOLLOW_UP_VISIT", "Follow-up visit", text("seen", "What was seen")),
            ),
        )
        val draft = draftOf(
            "WORKSHOP_OUTCOMES" to mapOf("result" to JsonPrimitive("Two buyers linked")),
            "CLUSTER_FOLLOW_UP_VISIT" to mapOf("seen" to JsonPrimitive("The vat is running again")),
        )

        val document = build(schema, draft)
        assertTrue(
            "a stage this build's catalogue has never heard of must still reach the file — the " +
                "registry refreshes from the API and the catalogue ships in the APK:\n" +
                printedText(document),
            printedText(document).contains("The vat is running again"),
        )
        assertTrue(
            "and the designer must be told it was placed at the end: ${document.warnings}",
            document.warnings.any { it.contains("Follow-up visit") },
        )
    }

    @Test
    fun `every special section is either rendered here or named as unsupported`() {
        val schema = SchemaResponse(
            version = "test",
            stages = listOf(
                StageDto(
                    number = 1, key = "WORKSHOP_SETUP", title = "Workshop setup",
                    entities = listOf(
                        EntityDto(
                            key = "workshopSetup", cardinality = "SINGLETON", title = "Workshop setup",
                            fields = listOf(
                                FieldDto(
                                    key = "designerName", label = "Designer", type = "TEXT",
                                    tier = "BASIC", required = true,
                                ),
                                FieldDto(
                                    key = "state", label = "State", type = "TEXT", tier = "BASIC",
                                ),
                                FieldDto(
                                    key = "coverPhoto", label = "Cover photograph", type = "IMAGE",
                                    tier = "BASIC", reportRole = "GALLERY",
                                ),
                                FieldDto(
                                    key = "briefingAudio", label = "Briefing", type = "AUDIO",
                                    tier = "BASIC",
                                ),
                            ),
                        )
                    ),
                )
            ),
        )
        val draft = WorkshopDraft(
            workshopId = "local-test",
            title = "Barpali cluster",
            stages = mapOf(
                "WORKSHOP_SETUP" to StageDraft(
                    stageId = "WORKSHOP_SETUP",
                    values = mapOf(
                        "designerName" to JsonPrimitive("A. Mohanty"),
                        "state" to JsonPrimitive("Odisha"),
                        "coverPhoto" to JsonPrimitive("media-1"),
                        "briefingAudio" to JsonPrimitive("audio-1"),
                    ),
                    custom = mapOf("loomsWorking" to JsonPrimitive(12)),
                ),
                "INTRODUCTORY_ADMIN_DOCUMENTATION" to StageDraft(
                    stageId = "INTRODUCTORY_ADMIN_DOCUMENTATION",
                    values = mapOf(
                        "acknowledgement" to
                            JsonPrimitive("The team thanks the weavers of Barpali."),
                    ),
                ),
                "SKETCH_DEVELOPMENT" to StageDraft(
                    stageId = "SKETCH_DEVELOPMENT",
                    rows = listOf(
                        DraftRow(id = "sketch#1", values = mapOf("name" to JsonPrimitive("Runner"))),
                    ),
                ),
                "PROTOTYPE_DEVELOPMENT" to StageDraft(
                    stageId = "PROTOTYPE_DEVELOPMENT",
                    rows = listOf(
                        DraftRow(
                            id = "prototype#1",
                            values = mapOf("name" to JsonPrimitive("Bandha table runner")),
                        )
                    ),
                ),
            ),
        )
        val customProbe = DwCustomCache(
            workshopId = "x", customSchemaVersion = "d1", complete = true,
            sections = listOf(
                DwCustomSectionDto(
                    id = "sec1", key = "loomAudit", stageKey = "WORKSHOP_SETUP", title = "Loom audit",
                    fields = listOf(
                        DwCustomFieldDto(
                            id = "f1", key = "loomsWorking", label = "Looms in working order",
                            type = "INT", tier = "BASIC",
                        ),
                    ),
                ),
            ),
        )
        val transcriptProbe = com.designprototype.workshop.data.DwTranscriptCache(
            workshopId = "x",
            items = listOf(
                com.designprototype.workshop.data.DwTranscriptItem(
                    mediaId = "audio-1", stageKey = "WORKSHOP_SETUP", stageNumber = 1,
                    fieldLabel = "Briefing", status = "COMPLETED", text = "We begin at the loom.",
                ),
            ),
            referencedIds = listOf("audio-1"),
        )
        SpecialSection.entries.forEach { special ->
            val template = reportTemplate("DCH_STANDARD").copy(
                sections = listOf(
                    if (special == SpecialSection.CUSTOM_SECTION) {
                        TemplateSection(special = special, customKey = "loomAudit")
                    } else {
                        TemplateSection(special = special)
                    }
                ),
            )
            val plan = ReportPlan(
                template = template,
                meta = reportMetaFor(ReportRecord(id = "x", title = "T"), "DCH_STANDARD", null, ""),
                theme = ReportTheme(),
                settings = mapOf("includeTranscripts" to JsonPrimitive(true)),
                warnings = emptyList(),
            )
            val document = buildWorkshopDocument(
                schema = schema, draft = draft, workshopId = "x", templateId = "DCH_STANDARD",
                warnings = emptyList(), accent = "",
                imageFor = { id -> ImageRef(source = "/tmp/$id.jpg", widthPx = 1600, heightPx = 1200) },
                plan = plan,
                customSections = customProbe,
                transcripts = transcriptProbe,
            )
            val drew = document.blocks.isNotEmpty()
            val declared = special in UNSUPPORTED_SECTIONS
            assertTrue(
                "$special draws nothing and is not listed in UNSUPPORTED_SECTIONS, so a template " +
                    "carrying it loses a whole section of the report with nothing said",
                drew || declared,
            )
            assertFalse(
                "$special is drawn AND listed as unsupported; the warning is now a lie",
                drew && declared,
            )
        }
    }
}
