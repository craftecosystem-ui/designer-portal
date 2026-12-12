package com.designprototype.workshop.data

import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonArray
import kotlinx.serialization.json.add
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DwWorkshopCardsTest {

    private val prototypeClientKey = "9f3b1c2d-4e5a-4b6c-8d7e-0f1a2b3c4d5e"

    private val artisanId = "cmr7q2xa1000btd4m0zq9pk3v"

    private val registry = SchemaResponse(
        version = "cards-spec",
        stages = listOf(
            StageDto(
                number = 3, key = "PARTICIPANTS", title = "Participants",
                entities = listOf(
                    EntityDto(
                        key = "participant", name = "DwParticipant", cardinality = "COLLECTION",
                        title = "Participating artisans", labelField = "name",
                        fields = listOf(
                            FieldDto(key = "artisanRef", label = "Artisan record", type = "REF", refModel = "Artisan"),
                            FieldDto(key = "serialNo", label = "S. No.", type = "INT"),
                            FieldDto(key = "name", label = "Artisan name", type = "TEXT"),
                            FieldDto(key = "village", label = "Village", type = "TEXT"),
                            FieldDto(key = "artisanCardNo", label = "Artisan ID / card number", type = "TEXT"),
                        ),
                    )
                ),
            ),
            StageDto(
                number = 6, key = "BASELINE", title = "Baseline products",
                entities = listOf(
                    EntityDto(
                        key = "existingProduct", name = "DwExistingProduct", cardinality = "COLLECTION",
                        title = "Existing products", labelField = "name",
                        fields = listOf(
                            FieldDto(key = "artisanRef", label = "Artisan", type = "REF", refModel = "Artisan"),
                            FieldDto(key = "name", label = "Product", type = "TEXT"),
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
                            FieldDto(key = "prototypeCode", label = "Prototype ID", type = "TEXT"),
                            FieldDto(key = "name", label = "Prototype name", type = "TEXT"),
                            FieldDto(key = "materials", label = "Materials", type = "TAGS"),
                        ),
                    )
                ),
            ),
        ),
    )

    private fun prototypeRow(clientKey: String, entryId: String? = null, name: String = "Low stool") = DraftRow(
        id = dwRowId("prototype", clientKey),
        values = buildMap {
            put("name", JsonPrimitive(name))
            put("prototypeCode", JsonPrimitive("PT-04"))
            put("materials", buildJsonArray { add("Sal wood"); add("Cane") })
            if (entryId != null) put("_entryId", JsonPrimitive(entryId))
        },
    )

    private fun participantRow(clientKey: String, artisanRef: String?) = DraftRow(
        id = dwRowId("participant", clientKey),
        values = buildMap {
            put("name", JsonPrimitive("Sita Devi"))
            put("serialNo", JsonPrimitive(4))
            put("village", JsonPrimitive("Bagru"))
            put("artisanCardNo", JsonPrimitive("RJ/BAG/2019/0148"))
            if (artisanRef != null) put("artisanRef", JsonPrimitive(artisanRef))
        },
    )

    private fun draftWith(stageKey: String, rows: List<DraftRow>) = WorkshopDraft(
        workshopId = "local-cards-spec",
        stages = mapOf(stageKey to StageDraft(stageId = stageKey, rows = rows)),
    )

    private val cardToken = "CXA1:D1:7K3QM9XA2F:QQPZR8FHGZPJXHBM"
    private val register by lazy {
        mapOf(
            artisanId to ArtisanDto(
                id = artisanId, name = "Sita Devi", place = "Bagru", status = "APPROVED",
                card = ArtisanCardWireDto("7K3QM9XA2F", "D-7K3QM-9XA2F-HQ", cardToken),
                aadhaarLast4 = "9012",
            )
        )
    }

    @Test
    fun `an artisan card prints the signed token, the village and the last four digits, and nothing else`() {
        val source = findRosterSource(registry)!!
        val rows = workshopCardRows(
            source,
            draftWith("PARTICIPANTS", listOf(participantRow("a1b2c3d4-0000-4000-8000-000000000001", artisanId))),
            emptyMap(),
        )
        val specs = workshopCardSpecs(DwWorkshopRecordType.ARTISAN, source, rows, register)
        assertEquals(1, specs.size)
        assertEquals("Sita Devi", specs[0].title)
        assertEquals(listOf("Bagru", "Aadhaar XXXX XXXX 9012"), specs[0].lines)
        assertEquals(artisanId, specs[0].id)
        assertTrue(specs[0].lines.none { it.contains("RJ/BAG") })
        val rendered = renderWorkshopCard(specs[0])
        assertTrue(rendered is DwCardRender.Ok)
        val ok = rendered as DwCardRender.Ok
        assertEquals(cardToken, ok.code)
        assertFalse(ok.code.contains(artisanId, ignoreCase = true))
        assertEquals("D-7K3QM-9XA2F-HQ", ok.printed)
        assertTrue(ok.code.none { it == '/' })
        assertTrue(!ok.code.contains("0148"))
        assertTrue("version ${ok.symbol.version}", ok.symbol.version <= 4)
    }

    @Test
    fun `a rendered tag round-trips through the printed form back to the same row`() {
        val source = findPrototypeSource(registry)!!
        val draft = draftWith("PROTOTYPE", listOf(prototypeRow(prototypeClientKey)))
        val rows = workshopCardRows(source, draft, emptyMap())
        val card = renderWorkshopCard(workshopCardSpecs(DwWorkshopRecordType.PROTOTYPE, source, rows)[0])
        assertTrue(card is DwCardRender.Ok)
        val ok = card as DwCardRender.Ok

        val decoded = decodeWorkshopCode(ok.printed)
        assertTrue(decoded is DwDecodeResult.Ok)
        val ref = (decoded as DwDecodeResult.Ok).ref
        assertEquals(DwWorkshopRecordType.PROTOTYPE, ref.recordType)
        assertEquals(prototypeClientKey, ref.id)

        val hit = findWorkshopCodeInDraft(ref, registry, draft, emptyMap())
        assertNotNull(hit)
        assertEquals("Low stool", hit!!.label)
        assertTrue(hit.detail.contains("Prototype development"))
        assertTrue(hit.detail.contains("PT-04"))
    }

    @Test
    fun `the anti-PII gate reaches the card surface`() {
        val aadhaarShaped = DwCardSpec(
            key = "k", recordType = DwWorkshopRecordType.PROTOTYPE,
            id = "2345 6789 0123", title = "Sita Devi", lines = emptyList(),
        )
        val card = renderWorkshopCard(aadhaarShaped)
        assertTrue(card is DwCardRender.Refused)
        assertTrue((card as DwCardRender.Refused).message.contains("Aadhaar"))
    }
}
