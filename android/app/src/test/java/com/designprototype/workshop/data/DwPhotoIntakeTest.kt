package com.designprototype.workshop.data

import com.designprototype.workshop.data.DwPhotoIntake.appendMediaRef
import com.designprototype.workshop.data.DwPhotoIntake.buildAnchors
import com.designprototype.workshop.data.DwPhotoIntake.intakePhotos
import com.designprototype.workshop.data.DwPhotoIntake.intakeSummary
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Test

class DwPhotoIntakeTest {

    private fun anchor(
        start: String,
        end: String = start,
        stageKey: String = "STAGE",
        stageNumber: Int = 1,
        stageTitle: String = "Stage",
        entityKey: String = "entity",
        entityTitle: String = "Entity",
        rowKey: String? = null,
        rowLabel: String? = null,
        fieldLabel: String = "Date",
        kind: DwAnchorKind = if (start == end) DwAnchorKind.DAY else DwAnchorKind.SPAN,
    ) = DwWorkshopAnchor(
        stageKey = stageKey,
        stageNumber = stageNumber,
        stageTitle = stageTitle,
        entityKey = entityKey,
        entityTitle = entityTitle,
        rowKey = rowKey,
        rowLabel = rowLabel,
        fieldLabel = fieldLabel,
        kind = kind,
        start = start,
        end = end,
    )

    private val workshopWindow = anchor(
        stageKey = "WORKSHOP_IDENTIFICATION",
        stageNumber = 1,
        stageTitle = "Workshop Identification",
        entityKey = "workshop",
        entityTitle = "Workshop",
        fieldLabel = "Start date – End date",
        kind = DwAnchorKind.SPAN,
        start = "2026-02-12",
        end = "2026-02-26",
    )

    private val log14 = anchor(
        stageKey = "PROTOTYPE_DEVELOPMENT",
        stageNumber = 13,
        stageTitle = "Prototype Development",
        entityKey = "prototypeStageLog",
        entityTitle = "Stage logs",
        rowKey = "row-14",
        rowLabel = "Warping the loom",
        start = "2026-02-14",
    )

    private val log18 = anchor(
        stageKey = "PROTOTYPE_DEVELOPMENT",
        stageNumber = 13,
        stageTitle = "Prototype Development",
        entityKey = "prototypeStageLog",
        entityTitle = "Stage logs",
        rowKey = "row-18",
        rowLabel = "Dyeing the weft",
        start = "2026-02-18",
    )

    private val closing = anchor(
        stageKey = "INSPECTION_CLOSING",
        stageNumber = 19,
        stageTitle = "Inspection & Closing",
        entityKey = "closing",
        entityTitle = "Closing",
        fieldLabel = "Closing date",
        start = "2026-02-26",
    )

    private val anchors = listOf(workshopWindow, log14, log18, closing)

    private fun photo(fileName: String, takenAt: String?, takenAtOffset: String? = null) =
        DwIntakePhoto(fileName, takenAt, takenAtOffset)

    @Test
    fun `nothing is dropped - every file picked comes back as a row, in the order picked`() {
        val rows = intakePhotos(
            listOf(
                photo("c.jpg", "2026:02:18 08:00:00"),
                photo("a.png", null),
                photo("b.jpg", "2026:01:01 12:00:00"),
                photo("d.jpg", "2026:02:14 10:00:00"),
            ),
            anchors,
        )

        assertEquals(listOf("c.jpg", "a.png", "b.jpg", "d.jpg"), rows.map { it.fileName })
        assertEquals(DwIntakeSummary(total = 4, proposed = 2, manual = 2), intakeSummary(rows))
    }

    private val registry = SchemaResponse(
        version = "test",
        stages = listOf(
            StageDto(
                number = 1,
                key = "WORKSHOP_IDENTIFICATION",
                title = "Workshop Identification",
                entities = listOf(
                    EntityDto(
                        key = "workshop",
                        name = "DwWorkshop",
                        cardinality = "SINGLETON",
                        title = "Workshop",
                        fields = listOf(
                            FieldDto(key = "startDate", label = "Start date", type = "DATE", tier = "BASIC", required = true),
                            FieldDto(key = "endDate", label = "End date", type = "DATE", tier = "BASIC", required = true),
                            FieldDto(key = "coverPhoto", label = "Cover photograph", type = "IMAGE", tier = "STANDARD"),
                        ),
                    ),
                ),
            ),
            StageDto(
                number = 13,
                key = "PROTOTYPE_DEVELOPMENT",
                title = "Prototype Development",
                entities = listOf(
                    EntityDto(
                        key = "prototypeStageLog",
                        name = "DwPrototypeStageLog",
                        cardinality = "COLLECTION",
                        title = "Stage logs",
                        labelField = "activity",
                        fields = listOf(
                            FieldDto(key = "logDate", label = "Date", type = "DATE", tier = "BASIC", required = true),
                            FieldDto(key = "activity", label = "Activity", type = "TEXT", tier = "BASIC", required = true),
                            FieldDto(key = "logPhotos", label = "Photographs", type = "IMAGE_LIST", tier = "BASIC"),
                        ),
                    ),
                ),
            ),
        ),
    )

    private fun text(value: String): JsonElement = JsonPrimitive(value)

    private val stageData = mapOf(
        "WORKSHOP_IDENTIFICATION" to DwStageData(
            singleton = mapOf("startDate" to text("2026-02-12"), "endDate" to text("2026-02-26")),
        ),
        "PROTOTYPE_DEVELOPMENT" to DwStageData(
            collections = mapOf(
                "prototypeStageLog" to listOf(
                    mapOf(
                        "_clientKey" to text("row-a"),
                        "_entryId" to text("server-a"),
                        "logDate" to text("2026-02-14"),
                        "activity" to text("Warping the loom"),
                    ),
                    mapOf(
                        "_entryId" to text("row-b"),
                        "logDate" to text("2026-02-18"),
                        "activity" to text("Dyeing the weft"),
                    ),
                    mapOf("_clientKey" to text("row-c"), "logDate" to text(""), "activity" to text("Undated note")),
                ),
            ),
        ),
    )

    @Test
    fun `the end-to-end path from registry to proposal picks the log row over the window`() {
        val built = buildAnchors(registry, stageData)
        val row = intakePhotos(listOf(photo("DSC_0041.JPG", "2026:02:14 10:22:33")), built).single()

        assertEquals("PROTOTYPE_DEVELOPMENT", row.proposals[0].anchor.stageKey)
        assertEquals("prototypeStageLog", row.proposals[0].anchor.entityKey)
        assertEquals("row-a", row.proposals[0].anchor.rowKey)
    }

    @Test
    fun `appendMediaRef appends once, and keeps a scalar the web would drop`() {
        assertEquals(JsonPrimitive("m2"), appendMediaRef(JsonPrimitive("m1"), "m2", multiple = false))

        val appended = appendMediaRef(JsonArray(listOf(JsonPrimitive("m1"))), "m2", multiple = true)
        assertEquals(JsonArray(listOf(JsonPrimitive("m1"), JsonPrimitive("m2"))), appended)

        assertEquals(appended, appendMediaRef(appended, "m2", multiple = true))

        assertEquals(
            JsonArray(listOf(JsonPrimitive("m1"), JsonPrimitive("m2"))),
            appendMediaRef(JsonPrimitive("m1"), "m2", multiple = true),
        )
    }
}
