package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DwDesignRatingsTest {

    private fun ranked(
        id: String,
        score: Double? = null,
        count: Int = 0,
        defaultPosition: Int = 0,
        placedPosition: Int = 0,
        ordinal: Int? = null,
    ) = RankedSubjectDto(
        subjectId = id,
        entityKey = "prototype",
        label = id.uppercase(),
        workshopId = "w1",
        score = score,
        ratingCount = count,
        defaultPosition = defaultPosition,
        placedPosition = placedPosition,
        ordinal = ordinal,
    )

    private fun row(
        clientKey: String,
        entryId: String? = null,
        entity: String = "prototype",
        extra: Map<String, String> = emptyMap(),
    ): DraftRow = DraftRow(
        id = dwRowId(entity, clientKey),
        values = buildMap {
            entryId?.let { put("_entryId", JsonPrimitive(it)) }
            extra.forEach { (key, value) -> put(key, JsonPrimitive(value)) }
        },
    )

    @Test
    fun `on a fixed list this device's own row order beats the server's ordinal`() {
        val items = listOf(
            ranked("a", defaultPosition = 1, placedPosition = 1),
            ranked("b", defaultPosition = 2, placedPosition = 2),
        )
        val heldNewestFirst = listOf("b", "a")
        assertEquals(
            listOf("b", "a"),
            dwOpeningOrder(items, DwFixedOrderStamp("Asha", "2026-08-20"), heldNewestFirst),
        )
    }

    @Test
    fun `a row the order does not name keeps its place at the end instead of being dropped`() {
        val rows = listOf(row("k1", "e1"), row("unsent"), row("k2", "e2"))
        val arranged = dwArrangeRows(rows, listOf("e2", "e1"), null)
        assertEquals(listOf("e2", "e1", null), arranged.map { it.dwEntryId() })
        assertEquals(3, arranged.size)
    }

    @Test
    fun `an order of eight pieces over zero held rows is refused rather than blanking the entity`() {
        val plan = dwPlanArrangement(
            held = emptyList(),
            order = listOf("e1", "e2"),
            stamp = DwFixedOrderStamp("Asha", "2026-08-26"),
            stageSeen = false,
        )
        val refused = plan as DwArrangementPlan.Refused
        assertTrue(refused.reason.contains("these pieces are not on this phone"))
    }

    @Test
    fun `returning to score order is refused on a stage this phone has never read`() {
        val plan = dwPlanArrangement(
            held = listOf(row("k1", "e1")),
            order = listOf("e1"),
            stamp = null,
            stageSeen = false,
        )
        val refused = plan as DwArrangementPlan.Refused
        assertTrue(refused.reason.contains("open this stage once with a connection"))
    }

    @Test
    fun `a readable stage writes the rearranged rows and carries the stamp with them`() {
        val plan = dwPlanArrangement(
            held = listOf(row("k1", "e1"), row("k2", "e2")),
            order = listOf("e2", "e1"),
            stamp = DwFixedOrderStamp("Asha", "2026-08-26"),
            stageSeen = true,
        )
        val write = plan as DwArrangementPlan.Write
        assertEquals(listOf("e2", "e1"), write.rows.map { it.dwEntryId() })
        assertEquals(DwFixedOrderStamp("Asha", "2026-08-26"), write.stamp)
        assertTrue(write.rows.all { it.entityKey() == "prototype" })
    }

    private val json = Json { ignoreUnknownKeys = true }

    @Test
    fun `the ledger's two booleans default to the conservative answer`() {
        val ledger = json.decodeFromString<SubjectLedgerDto>("""{"round":"PEER"}""")
        assertFalse(ledger.canReadLedger)
        assertFalse(ledger.namesShown)
        assertEquals(0, ledger.summary.ratingCount)
        assertNull(ledger.summary.score)
    }

    @Test
    fun `the request body sends only what the designer filled in`() {
        val body = DesignRatingBody(subjectId = "s1", round = "PEER", score = 4)
        val encoded = Json.encodeToString(DesignRatingBody.serializer(), body)
        assertEquals("""{"subjectId":"s1","round":"PEER","score":4}""", encoded)
    }
}
