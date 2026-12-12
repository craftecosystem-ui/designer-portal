package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DwStageRefusalSurvivesTheStageTest {

    private val spec = StageDto(
        number = 17,
        key = "COSTING",
        title = "Costing",
        entities = listOf(
            EntityDto(
                key = "costing", cardinality = "SINGLETON", title = "Costing",
                fields = listOf(
                    FieldDto(key = "totalCost", label = "Total cost", type = "MONEY"),
                ),
            ),
            EntityDto(
                key = "costLine", cardinality = "COLLECTION", title = "Cost line",
                fields = listOf(
                    FieldDto(key = "amount", label = "Amount", type = "MONEY"),
                ),
            ),
        ),
    )

    private fun entries(vararg rowKeys: String): List<StageEntryBody> = buildList {
        add(StageEntryBody(entityKey = "costing", data = JsonObject(emptyMap())))
        rowKeys.forEachIndexed { index, key ->
            add(
                StageEntryBody(
                    entityKey = "costLine",
                    ordinal = index,
                    data = buildJsonObject { put("_clientKey", key) },
                )
            )
        }
    }

    private fun errors(vararg pairs: Pair<String, Map<String, String>>): Map<String, JsonElement> =
        pairs.associate { (scope, fields) ->
            scope to buildJsonObject { fields.forEach { (key, message) -> put(key, message) } }
        }

    @Test
    fun `the record survives the on-disk round trip, and an older draft decodes to null`() {
        val json = Json { ignoreUnknownKeys = true; encodeDefaults = true }
        val record = StageSyncRecord(
            signature = "sha",
            refusedFields = 2,
            refusal = DwStageRefusalRecord(
                errors = errors("costLine[1]" to mapOf("amount" to "must be a number")),
                sent = entries("row-a", "row-b").map(::dwSentEntryOf),
                at = "2026-08-13T00:31:00Z",
                droppedCustomKeys = listOf("dyeVatCount"),
            ),
        )

        val restored = json.decodeFromString(
            StageSyncRecord.serializer(),
            json.encodeToString(StageSyncRecord.serializer(), record),
        )
        assertEquals(record, restored)
        val stored = requireNotNull(restored.refusal)
        assertEquals(3, stored.sent.size)
        assertEquals("row-b", stored.sent[2].rowKey)
        assertEquals(listOf("dyeVatCount"), stored.droppedCustomKeys)

        val older = json.decodeFromString(
            StageSyncRecord.serializer(),
            """{"signature":"sha","refusedFields":2}""",
        )
        assertNull("additive and defaulted, so an older draft behaves exactly as it did", older.refusal)
        assertEquals(2, older.refusedFields)

        assertTrue(
            json.encodeToString(StageSyncRecord.serializer(), StageSyncRecord()).contains("\"refusal\":null")
        )
    }

    @Test
    fun `the same refusal decodes to the same box on the wire and an hour later off disk`() {
        val sentEntries = entries("row-a", "row-b")
        val errorMap = errors("costLine[2]" to mapOf("amount" to "must be a number"))

        val onTheWire = dwDecodeStageRefusals(spec, sentEntries, errorMap)
        val offDisk = requireNotNull(
            dwRestoreStageRefusals(
                spec,
                DwStageRefusalRecord(
                    errors = errorMap,
                    sent = sentEntries.map(::dwSentEntryOf),
                    at = "2026-08-13T00:31:00Z",
                ),
            )
        )

        val wire = onTheWire.refusals.single()
        val disk = offDisk.refusals.single()
        assertEquals("the second row of the collection, not the second entry", 1, wire.rowIndex)
        assertEquals(wire.rowIndex, disk.rowIndex)
        assertEquals(wire.address, disk.address)
        assertEquals("costLine[1]", disk.address)
        assertEquals(wire.fieldKey, disk.fieldKey)
        assertEquals("Amount", disk.label)
        assertEquals("row-b", disk.rowKey)
        assertEquals(onTheWire.byAddress, offDisk.byAddress)
    }

    @Test
    fun `a save that refused nothing stores nothing, so the card cannot outlive the correction`() {
        assertTrue(DwStageRefusalRecord().isEmpty)
        assertTrue(
            "the ordering alone is not a refusal — a clean save sends entries too",
            DwStageRefusalRecord(sent = entries("row-a").map(::dwSentEntryOf)).isEmpty
        )
        assertFalse(
            DwStageRefusalRecord(
                errors = errors("costing" to mapOf("totalCost" to "no")),
            ).isEmpty
        )
        assertFalse(DwStageRefusalRecord(droppedCustomKeys = listOf("dyeVatCount")).isEmpty)

        assertNull("nothing stored means no card", dwRestoreStageRefusals(spec, DwStageRefusalRecord()))
        assertNull("and no record at all is the same answer", dwRestoreStageRefusals(spec, null))
    }

    @Test
    fun `a stored dropped custom key alone still draws the card, with its own clause`() {
        val report = requireNotNull(
            dwRestoreStageRefusals(
                spec,
                DwStageRefusalRecord(
                    at = "2026-08-13T00:31:00Z",
                    droppedCustomKeys = listOf("dyeVatCount"),
                ),
            )
        )

        assertEquals("nobody objected to an answer here", 0, report.count)
        assertTrue(report.refusals.isEmpty())
        assertFalse("but there is something to say, so it is not empty", report.isEmpty)
        val heading = report.heading
        assertFalse(
            "the claim that contradicted the same response:\n$heading",
            heading.contains("Everything else in this stage was saved. ")
        )
        assertTrue(heading, heading.contains("which the sections no longer ask"))
        assertTrue(
            "and the remedy, which is a refresh and not a retype",
            heading.contains("open this workshop once with a connection")
        )
        assertTrue(heading, heading.contains("Nothing you typed has been thrown away"))
    }

    @Test
    fun `a row that inherits a deleted row's position does not inherit its measured holding`() {
        val before = dwHoldingsFrom(
            dwDecodeStageRefusals(
                spec,
                entries("row-a", "row-b"),
                errors("costLine[2]" to mapOf("amount" to "must be a number")),
            ),
            StageBucketDto(
                collections = mapOf(
                    "costLine" to listOf(
                        buildJsonObject { put("_clientKey", "row-a"); put("amount", 100) },
                        buildJsonObject { put("_clientKey", "row-b"); put("amount", 900) },
                    )
                )
            ),
        )
        assertEquals("900", before.refusals.single().held.text)
        assertFalse(before.needsRead)

        val afterDeletion = dwDecodeStageRefusals(
            spec,
            entries("row-b"),
            errors("costLine[1]" to mapOf("amount" to "must be a number")),
        )
        assertEquals(
            "the same box on screen, which is exactly why the address cannot be the identity",
            "costLine[0]", afterDeletion.refusals.single().address,
        )

        val carried = dwCarryHoldings(before, afterDeletion)
        assertEquals(
            "the row's own key is what a measurement belongs to",
            "900", carried.refusals.single().held.text,
        )
        assertFalse("and it is still measured, so no second read is spent", carried.needsRead)

        val differentRow = dwCarryHoldings(
            before,
            dwDecodeStageRefusals(
                spec,
                entries("row-c"),
                errors("costLine[1]" to mapOf("amount" to "must be a number")),
            ),
        )
        assertEquals(
            DwHeldState.UNRECORDED,
            differentRow.refusals.single().held.state,
        )
        assertTrue("so one read corrects it", differentRow.needsRead)
    }
}
