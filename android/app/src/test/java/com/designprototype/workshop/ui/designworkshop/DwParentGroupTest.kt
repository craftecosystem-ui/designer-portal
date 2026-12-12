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
import com.designprototype.workshop.report.REPORT_TEMPLATES
import com.designprototype.workshop.report.ReportDocument
import com.designprototype.workshop.report.Run
import com.designprototype.workshop.report.TableBlock
import com.designprototype.workshop.report.TocBlock
import com.designprototype.workshop.report.renderDocx
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.ByteArrayOutputStream
import java.io.File
import java.util.zip.ZipInputStream

class DwParentGroupTest {

    private val registryJson = Json { ignoreUnknownKeys = true }

    private fun text(key: String, label: String, role: String = "TABLE_COLUMN") =
        FieldDto(key = key, label = label, type = "TEXT", reportRole = role)

    private fun ref(key: String, label: String, model: String, role: String) =
        FieldDto(key = key, label = label, type = "REF", refModel = model, reportRole = role)

    private fun costingSchema() = SchemaResponse(
        version = "test",
        stages = listOf(
            StageDto(
                number = 16, key = "FINAL_PROTOTYPE_DOCUMENTATION", title = "Final prototype documentation",
                entities = listOf(
                    EntityDto(
                        key = "finalProduct", name = "DwFinalProduct", cardinality = "COLLECTION",
                        title = "Final products", labelField = "name",
                        fields = listOf(text("name", "Product name")),
                    )
                )
            ),
            StageDto(
                number = 17, key = "COSTING_MARKET_LINKAGE", title = "Costing and market linkage",
                entities = listOf(
                    EntityDto(
                        key = "costSheet", name = "DwCostSheet", cardinality = "COLLECTION",
                        title = "Cost sheets", labelField = "productRef",
                        fields = listOf(
                            ref("productRef", "Product", "DwFinalProduct", "TABLE_COLUMN"),
                            text("totalCost", "Total cost"),
                        ),
                    ),
                    EntityDto(
                        key = "costMaterialLine", name = "DwCostMaterialLine",
                        cardinality = "COLLECTION", title = "Material cost lines",
                        parent = "costSheet", labelField = "item",
                        fields = listOf(
                            ref("costSheetRef", "Cost sheet", "DwCostSheet", "HIDDEN"),
                            text("item", "Item"),
                            text("amount", "Amount"),
                        ),
                    ),
                    EntityDto(
                        key = "costLabourLine", name = "DwCostLabourLine",
                        cardinality = "COLLECTION", title = "Labour cost lines",
                        parent = "costSheet", labelField = "task",
                        fields = listOf(
                            ref("costSheetRef", "Cost sheet", "DwCostSheet", "HIDDEN"),
                            text("task", "Task"),
                            text("amount", "Amount"),
                        ),
                    ),
                    EntityDto(
                        key = "buyerLink", name = "DwBuyerLink", cardinality = "COLLECTION",
                        title = "Buyer linkages", labelField = "buyerName",
                        fields = listOf(text("buyerName", "Buyer"), text("interest", "Interest")),
                    ),
                )
            ),
        )
    )

    private fun row(id: String, vararg values: Pair<String, String>) =
        DraftRow(id = id, values = values.associate { (k, v) -> k to JsonPrimitive(v) })

    private fun costingDraft() = WorkshopDraft(
        workshopId = "local-test",
        title = "Barpali cluster",
        stages = mapOf(
            "FINAL_PROTOTYPE_DOCUMENTATION" to StageDraft(
                stageId = "FINAL_PROTOTYPE_DOCUMENTATION",
                rows = listOf(
                    row("finalProduct#r1", "_entryId" to "fp1", "name" to "Sambalpuri stole"),
                    row("finalProduct#r2", "_entryId" to "fp2", "name" to "Ikat cushion cover"),
                ),
            ),
            "COSTING_MARKET_LINKAGE" to StageDraft(
                stageId = "COSTING_MARKET_LINKAGE",
                rows = listOf(
                    row("costSheet#r1", "_entryId" to "cs1", "productRef" to "fp1", "totalCost" to "1200"),
                    row("costSheet#r2", "_entryId" to "cs2", "productRef" to "fp2", "totalCost" to "640"),

                    row("costMaterialLine#r1", "_entryId" to "m1", "costSheetRef" to "cs1",
                        "item" to "Tussar yarn", "amount" to "750"),
                    row("costMaterialLine#r2", "_entryId" to "m2", "costSheetRef" to "cs2",
                        "item" to "Cotton yarn", "amount" to "240"),
                    row("costMaterialLine#r3", "_entryId" to "m3", "costSheetRef" to "cs1",
                        "item" to "Natural dye", "amount" to "200"),
                    row("costMaterialLine#r4", "_entryId" to "m4", "costSheetRef" to "",
                        "item" to "Zari thread", "amount" to "90"),
                    row("costMaterialLine#r5", "_entryId" to "m5",
                        "costSheetRef" to "cmsdeletedsheet0001",
                        "item" to "Lining cloth", "amount" to "60"),

                    row("costLabourLine#r1", "_entryId" to "l1", "costSheetRef" to "cs2",
                        "task" to "Weaving", "amount" to "1600"),
                    row("costLabourLine#r2", "_entryId" to "l2", "costSheetRef" to "cs1",
                        "task" to "Dyeing", "amount" to "700"),

                    row("buyerLink#r1", "_entryId" to "b1", "buyerName" to "Tantuja",
                        "interest" to "Bulk order"),
                ),
            ),
        )
    )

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

    private fun under(
        document: ReportDocument,
        heading: String,
        cell: (List<List<Run>>) -> String,
    ): List<Pair<String, MutableList<String>>> {
        val blocks = document.blocks.filter { it is HeadingBlock || it is TableBlock }
        val start = blocks.indexOfFirst { it is HeadingBlock && runText(it.runs) == heading }
        assertTrue("no heading reads \"$heading\"; headings were ${headings(document)}", start >= 0)
        val level = (blocks[start] as HeadingBlock).level
        val out = ArrayList<Pair<String, MutableList<String>>>()
        for (block in blocks.drop(start + 1)) {
            when (block) {
                is HeadingBlock -> {
                    if (block.level <= level) break
                    if (block.level == level + 1) out.add(runText(block.runs) to ArrayList())
                    else out.lastOrNull()?.second?.add(runText(block.runs))
                }
                is TableBlock -> out.lastOrNull()?.second?.addAll(block.rows.map(cell))
                else -> Unit
            }
        }
        return out
    }

    private fun groups(document: ReportDocument, heading: String) =
        under(document, heading) { row -> runText(row.first()) }

    private fun headings(document: ReportDocument) =
        document.blocks.filterIsInstance<HeadingBlock>().map { runText(it.runs) }

    @Test
    fun `every line that was recorded is still printed exactly once`() {
        val printed = groups(build(costingSchema(), costingDraft()), "Material cost lines")
            .flatMap { it.second }
        assertEquals(
            listOf("Cotton yarn", "Lining cloth", "Natural dye", "Tussar yarn", "Zari thread"),
            printed.sorted(),
        )
    }

    @Test
    fun `a line entered offline finds its sheet through the local row key`() {
        val schema = costingSchema()
        val draft = WorkshopDraft(
            workshopId = "local-test",
            stages = mapOf(
                "COSTING_MARKET_LINKAGE" to StageDraft(
                    stageId = "COSTING_MARKET_LINKAGE",
                    rows = listOf(
                        row("costSheet#kzzq1p8n4m2wd7xr", "totalCost" to "1200"),
                        row("costMaterialLine#r1", "costSheetRef" to "kzzq1p8n4m2wd7xr",
                            "item" to "Tussar yarn", "amount" to "750"),
                    ),
                )
            )
        )
        val found = groups(build(schema, draft), "Material cost lines")
        assertEquals(listOf("Cost sheets 1"), found.map { it.first })
        assertEquals(listOf("Tussar yarn"), found.single().second.toList())
    }

    private fun shippedRegistry(): SchemaResponse {
        var dir: File? = File(".").absoluteFile
        while (dir != null) {
            for (candidate in listOf(
                File(dir, "src/main/assets/design-workshop-schema.json"),
                File(dir, "app/src/main/assets/design-workshop-schema.json"),
                File(dir, "android/app/src/main/assets/design-workshop-schema.json"),
            )) {
                if (candidate.isFile) {
                    return registryJson
                        .decodeFromString(SchemaResponse.serializer(), candidate.readText())
                }
            }
            dir = dir.parentFile
        }
        throw AssertionError("design-workshop-schema.json not found from ${File(".").absolutePath}")
    }

    private fun filler(field: FieldDto): JsonElement? = when (field.type) {
        "IMAGE", "IMAGE_LIST", "FILE", "AUDIO", "VIDEO", "GEO", "RICH_TEXT" -> null
        "INT", "DECIMAL", "MONEY", "PERCENT" -> JsonPrimitive(7)
        "BOOL" -> JsonPrimitive(true)
        "DATE" -> JsonPrimitive("2026-02-03")
        "TIME" -> JsonPrimitive("10:30")
        "ENUM" -> field.options.firstOrNull()?.let { JsonPrimitive(it.value) }
        "MULTI_ENUM", "TAGS" -> null
        "REF" -> JsonPrimitive("e0")
        else -> JsonPrimitive("${field.key} value")
    }

    private fun filledDraft(schema: SchemaResponse) = WorkshopDraft(
        workshopId = "local-test",
        title = "Barpali cluster",
        stages = schema.stages.associate { stage ->
            stage.key to StageDraft(
                stageId = stage.key,
                order = stage.number,
                values = stage.entities.filter { it.cardinality == "SINGLETON" }
                    .flatMap { it.fields }
                    .mapNotNull { field -> filler(field)?.let { field.key to it } }
                    .toMap(),
                rows = stage.entities.filter { it.cardinality != "SINGLETON" }.flatMap { entity ->
                    (0 until 3).map { index ->
                        DraftRow(
                            id = "${entity.key}#r$index",
                            values = entity.fields
                                .mapNotNull { field -> filler(field)?.let { field.key to it } }
                                .toMap() + ("_entryId" to JsonPrimitive("e$index")),
                        )
                    }
                },
            )
        }
    )

    @Test
    fun `every collection of the shipped registry keeps every one of its rows`() {
        val schema = shippedRegistry()
        val stripped = schema.copy(
            stages = schema.stages.map { stage ->
                stage.copy(entities = stage.entities.map { it.copy(parent = "") })
            }
        )
        val draft = filledDraft(schema)
        fun rowsByCaption(document: ReportDocument) = document.blocks
            .filterIsInstance<TableBlock>()
            .groupBy { it.caption }
            .mapValues { (_, tables) -> tables.sumOf { it.rows.size } }
        assertEquals(rowsByCaption(build(stripped, draft)), rowsByCaption(build(schema, draft)))
    }
}
