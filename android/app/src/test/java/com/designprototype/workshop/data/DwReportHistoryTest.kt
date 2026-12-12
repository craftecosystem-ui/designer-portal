package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DwReportHistoryTest {

    private val t0 = "2026-08-01T09:00:00+00:00"
    private val t1 = "2026-08-05T09:00:00+00:00"
    private val t2 = "2026-08-10T09:00:00Z"
    private val now = "2026-08-20T09:00:00+00:00"

    private fun export(
        id: String,
        at: String?,
        generation: Int = 0,
        checksum: String? = "aa",
        onDevice: Boolean = false,
        format: String = "DOCX",
        template: String = "DCH_STANDARD",
        schema: String? = "v1",
        size: Long? = 1_000L,
        pages: Int? = 10,
    ) = DwExportRecordDto(
        id = id,
        generation = generation,
        format = format,
        templateId = template,
        fileName = "$id.docx",
        fileSizeBytes = size,
        pageCount = pages,
        checksumSha256 = checksum,
        generatedOnDevice = onDevice,
        schemaVersion = schema,
        generatedAt = at,
    )

    private fun entry(
        id: String,
        stage: String,
        created: String?,
        updated: String? = created,
        deleted: String? = null,
    ) = DwEntryTimestampDto(
        id = id,
        stageKey = stage,
        entityKey = "$stage:main",
        createdAt = created,
        updatedAt = updated,
        deletedAt = deleted,
    )

    private fun history(
        exports: List<DwExportRecordDto> = listOf(export("e1", t0), export("e2", t2, onDevice = true)),
        entries: List<DwEntryTimestampDto> = listOf(
            entry("s1", "SETUP", created = "2026-07-30T09:00:00+00:00"),
            entry("c1", "COSTS", created = "2026-07-30T09:00:00+00:00", updated = t1),
            entry("c2", "COSTS", created = t1),
        ),
        workshopUpdatedAt: String? = t1,
        entriesTruncated: Boolean = false,
        exportsTruncated: Boolean = false,
        completeness: Map<String, StageCompletenessDto> = mapOf(
            "SETUP" to StageCompletenessDto(stageKey = "SETUP", percent = 80, requiredFilled = 4, requiredTotal = 5)
        ),
    ) = DwReportHistoryDto(
        workshopId = "w1",
        workshopUpdatedAt = workshopUpdatedAt,
        serverTime = now,
        completeness = completeness,
        exports = exports,
        exportsTruncated = exportsTruncated,
        entries = entries,
        entriesTruncated = entriesTruncated,
    )

    @Test
    fun `one stage was written to and the other is provably identical`() {
        val diff = dwDiffExports(history(), "e1", "e2")!!

        assertEquals(listOf("COSTS"), diff.touchedStageKeys)
        assertEquals(listOf("SETUP"), diff.untouchedStageKeys)
        assertTrue(diff.byStage.getValue("COSTS").touched)
        assertFalse(diff.byStage.getValue("SETUP").touched)
    }

    @Test
    fun `added, rewritten and removed are counted apart`() {
        val diff = dwDiffExports(history(), "e1", "e2")!!
        val costs = diff.byStage.getValue("COSTS")
        assertEquals("the row created inside the window is an addition", 1, costs.rowsAdded)
        assertEquals("the pre-existing row saved inside the window is a rewrite", 1, costs.rowsRewritten)
        assertEquals(0, costs.rowsRemoved)
    }

    @Test
    fun `a row struck out inside the window is REMOVED, which no other payload in this API can show`() {
        val struck = entry("c3", "COSTS", created = "2026-07-30T09:00:00+00:00", updated = t1, deleted = t1)
        val diff = dwDiffExports(history(entries = listOf(struck)), "e1", "e2")!!
        assertEquals(1, diff.byStage.getValue("COSTS").rowsRemoved)
        assertEquals(0, diff.byStage.getValue("COSTS").rowsRewritten)
    }

    @Test
    fun `a capped timeline withdraws every claim of identical data`() {
        val capped = history(entriesTruncated = true)
        val diff = dwDiffExports(capped, "e1", "e2")!!
        assertFalse(diff.timelineComplete)

        assertEquals(listOf("SETUP"), diff.untouchedStageKeys)
        val headline = dwDiffHeadline(diff, absolute = true, windowTruncated = false)
        assertFalse(headline.contains("identical"))
        assertTrue(dwDiffLimits(diff, capped).any { it.contains("timeline was capped") })
    }
}
