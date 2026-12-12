package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Test

class StagePayloadAuthorityTest {

    private val spec = StageDto(
        number = 5,
        key = "TRADITIONAL_PROCESS_BASELINE",
        title = "Traditional process baseline",
        entities = listOf(
            EntityDto(
                key = "traditionalProcess", cardinality = "SINGLETON", title = "Traditional process",
                fields = listOf(FieldDto(key = "currentProblems", label = "Current problems", type = "LONG_TEXT"))
            ),
            EntityDto(
                key = "processStep", cardinality = "COLLECTION", title = "Process step",
                fields = listOf(FieldDto(key = "name", label = "Name", type = "TEXT"))
            ),
            EntityDto(
                key = "tool", cardinality = "COLLECTION", title = "Tool",
                fields = listOf(FieldDto(key = "name", label = "Name", type = "TEXT"))
            ),
            EntityDto(
                key = "rawMaterial", cardinality = "COLLECTION", title = "Raw material",
                fields = listOf(FieldDto(key = "name", label = "Name", type = "TEXT"))
            ),
        )
    )

    private fun build(stored: StageDraft?, record: StageSyncRecord? = null) =
        buildStageBody(spec, stored, emptyMap(), isAuthoritative(stored, record)).body

    @Test
    fun `a stale entity key cannot be sent as a deletion instruction`() {
        val draft = StageDraft(
            stageId = spec.key,
            stageSeen = true,
            emptiedEntities = listOf("tool", "somethingTheRegistryDropped", "traditionalProcess"),
        )
        assertEquals(listOf("tool"), build(draft).emptiedEntities)
    }
}
