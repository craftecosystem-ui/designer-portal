package com.designprototype.workshop.data

import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.add
import kotlinx.serialization.json.addJsonObject
import kotlinx.serialization.json.buildJsonArray
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put
import kotlinx.serialization.json.putJsonArray
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.util.Locale

class DwWorkshopSearchTest {

    private val registry = SchemaResponse(
        version = "spec",
        enums = mapOf(
            "fabricFamily" to listOf(
                EnumOption(value = "COTTON", label = "Cotton"),
                EnumOption(value = "MUGA_TUSSAR", label = "Wild silk"),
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
                            FieldDto(key = "craftName", label = "Craft name", type = "TEXT", tier = "BASIC"),
                            FieldDto(key = "craftRef", label = "Craft", type = "REF", tier = "BASIC", refModel = "Craft"),
                            FieldDto(
                                key = "fabricFamily", label = "Fabric family", type = "ENUM",
                                tier = "STANDARD", enumName = "fabricFamily",
                            ),
                            FieldDto(key = "background", label = "Background", type = "RICH_TEXT", tier = "BASIC"),
                            FieldDto(
                                key = "retiredNote", label = "Retired note", type = "TEXT",
                                tier = "BASIC", deprecated = true,
                            ),
                        ),
                    )
                ),
            ),
            StageDto(
                number = 5, key = "PROCESS", title = "Traditional process",
                entities = listOf(
                    EntityDto(
                        key = "tool", name = "DwTool", cardinality = "COLLECTION",
                        title = "Tools", labelField = "name",
                        fields = listOf(
                            FieldDto(key = "name", label = "Tool name", type = "TEXT", tier = "BASIC"),
                            FieldDto(key = "localName", label = "Local name", type = "TEXT", tier = "BASIC"),
                            FieldDto(key = "tags", label = "Tags", type = "TAGS", tier = "STANDARD"),
                            FieldDto(key = "photo", label = "Photograph", type = "IMAGE", tier = "STANDARD"),
                            FieldDto(
                                key = "photoCaption", label = "Photograph caption", type = "TEXT",
                                tier = "STANDARD", captionFor = "photo",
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
                            FieldDto(key = "name", label = "Prototype name", type = "TEXT", tier = "BASIC")
                        ),
                    ),
                    EntityDto(
                        key = "prototypeStageLog", name = "DwPrototypeStageLog", cardinality = "COLLECTION",
                        title = "Stage log", parent = "prototype", labelField = "stageName",
                        fields = listOf(
                            FieldDto(key = "stageName", label = "Stage", type = "TEXT", tier = "BASIC"),
                            FieldDto(
                                key = "prototypeRef", label = "Prototype", type = "REF",
                                tier = "BASIC", refModel = "DwPrototype",
                            ),
                        ),
                    ),
                ),
            ),
        ),
    )

    private fun text(value: String): JsonElement = JsonPrimitive(value)

    private fun stage(stageKey: String, singleton: Map<String, JsonElement> = emptyMap(), rows: List<DraftRow> = emptyList()) =
        StageDraft(stageId = stageKey, values = singleton, rows = rows)

    private fun row(entityKey: String, rowKey: String, values: Map<String, JsonElement>) =
        DraftRow(id = dwRowId(entityKey, rowKey), values = values)

    private fun draftWith(vararg stages: StageDraft) =
        WorkshopDraft(workshopId = "dwlocal-spec", stages = stages.associateBy { it.stageId })

    private val background = buildJsonObject {
        putJsonArray("blocks") {
            addJsonObject {
                put("kind", "PARAGRAPH")
                putJsonArray("spans") {
                    addJsonObject { put("text", "The ground was left undyed rather than the usual indigo.") }
                }
            }
            addJsonObject {
                put("kind", "BULLET_ITEM")
                putJsonArray("spans") {
                    addJsonObject { put("text", "Vat dyeing is done in the shared dye house.") }
                }
            }
        }
    }

    private val draft = draftWith(
        stage(
            "SETUP",
            singleton = mapOf(
                "craftName" to text("Sāmbalpurī bandha"),
                "craftRef" to text("cmcraft000000000000000001"),
                "fabricFamily" to text("MUGA_TUSSAR"),
                "background" to background,
                "retiredNote" to text("This field is deprecated and no form draws it."),
            ),
        ),
        stage(
            "PROCESS",
            rows = listOf(
                row(
                    "tool", "tool-1",
                    mapOf(
                        "name" to text("Four-treadle pit loom"),
                        "localName" to text("Gada tanta (ଗାଡ଼ ତନ୍ତ)"),
                        "tags" to buildJsonArray { add("Loom"); add("Pit") },
                        "photo" to text("cmmedia00000000000000001"),
                        "photoCaption" to text("Pit loom in the weaving room at Barpali."),
                    ),
                )
            ),
        ),
        stage(
            "PROTOTYPE",
            rows = listOf(
                row(
                    "prototype", "proto-1",
                    mapOf(
                        "_entryId" to text("cmproto00000000000000001"),
                        "name" to text("Phoda kumbha table runner"),
                    ),
                ),
                row(
                    "prototypeStageLog", "log-1",
                    mapOf(
                        "stageName" to text("Warping and beam dressing"),
                        "prototypeRef" to text("cmproto00000000000000001"),
                    ),
                ),
            ),
        ),
    )

    private val index = DwWorkshopSearch.buildIndex(registry, draft)

    private fun hitsFor(query: String): List<DwWorkshopSearchHit> =
        DwWorkshopSearch.search(index, query).hits

    private fun only(query: String): DwWorkshopSearchHit {
        val hits = hitsFor(query)
        assertEquals("\"$query\" matched exactly one field", 1, hits.size)
        return hits[0]
    }

    private fun marked(hit: DwWorkshopSearchHit): String =
        hit.snippet.segments.joinToString("") { if (it.match) "[${it.text}]" else it.text }

    private fun onlyHitOver(value: String, query: String): DwWorkshopSearchHit {
        val one = draftWith(stage("SETUP", singleton = mapOf("craftName" to text(value))))
        val hits = DwWorkshopSearch.search(DwWorkshopSearch.buildIndex(registry, one), query).hits
        assertEquals("\"$query\" matched exactly one field of \"$value\"", 1, hits.size)
        return hits[0]
    }

    @Test
    fun `an Odia query finds an Odia value, and says which field it is in`() {
        val hit = only("ତନ୍ତ")
        assertEquals(5, hit.stageNumber)
        assertEquals("Traditional process", hit.stageTitle)
        assertEquals("Tools", hit.entityTitle)
        assertEquals("Four-treadle pit loom", hit.recordTitle)
        assertEquals("Local name", hit.fieldLabel)
        assertTrue(marked(hit), marked(hit).contains("[ତନ୍ତ]"))
    }

    @Test
    fun `a value typed with one spelling of a nukta letter is found by a query typed with the other`() {
        val hit = onlyHitOver("\u0B17\u0B3E\u0B5C \u0B24\u0B28\u0B4D\u0B24", "\u0B17\u0B3E\u0B21\u0B3C")
        assertEquals("[\u0B17\u0B3E\u0B5C] \u0B24\u0B28\u0B4D\u0B24", marked(hit))
    }

    @Test
    fun `a REF is searched by the label it resolves to, never by its cuid`() {
        val viaRef = hitsFor("phoda kumbha").firstOrNull { it.fieldKey == "prototypeRef" }
        assertNotNull("the reference field itself is a hit for the referenced row's name", viaRef)
        assertEquals("Stage log", viaRef!!.entityTitle)
        assertEquals("Warping and beam dressing", viaRef.recordTitle)
        assertEquals("log-1", viaRef.rowKey)
        assertTrue(marked(viaRef), marked(viaRef).contains("[Phoda]"))

        assertEquals(0, hitsFor("cmproto00000000000000001").size)
    }

    @Test
    fun `RICH_TEXT is indexed as prose, not as its stored JSON`() {
        val hit = only("indigo")
        assertEquals("Background", hit.fieldLabel)
        assertTrue(marked(hit), marked(hit).contains("[indigo]"))
        assertEquals(0, hitsFor("blocks").size)
        assertEquals(0, hitsFor("paragraph").size)
        assertEquals(1, hitsFor("dye house").size)
    }

    @Test
    fun `an empty draft indexes to nothing rather than failing`() {
        val empty = DwWorkshopSearch.buildIndex(registry, null)
        assertEquals(0, empty.fieldCount)
        assertEquals(0, empty.stageCount)
        assertEquals(DwSearchStatus.SEARCHED, DwWorkshopSearch.search(empty, "indigo").status)
        assertEquals(0, DwWorkshopSearch.search(empty, "indigo").total)
    }
}
