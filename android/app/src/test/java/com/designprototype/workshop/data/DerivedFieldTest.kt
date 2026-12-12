package com.designprototype.workshop.data

import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Test

class DerivedFieldTest {

    private val duration = FieldDto(
        key = "durationDays", label = "Duration", type = "INT", unit = "days",
        derivedKind = "DAYS_BETWEEN", derivedFrom = listOf("startDate", "endDate"),
    )

    private val amount = FieldDto(
        key = "amount", label = "Amount", type = "MONEY", unit = "INR",
        derivedKind = "PRODUCT", derivedFrom = listOf("quantity", "rate"),
    )

    private val totalCost = FieldDto(
        key = "totalCost", label = "Total cost", type = "MONEY", unit = "INR",
        derivedKind = "SUM",
        derivedFrom = listOf(
            "materialCost", "labourCost", "packagingCost", "finishingCost", "transportCost",
            "overheadCost",
        ),
    )

    private fun row(vararg pairs: Pair<String, String>): Map<String, JsonElement> =
        pairs.associate { (key, value) -> key to JsonPrimitive(value) }

    private fun derived(field: FieldDto, row: Map<String, JsonElement>): String? =
        DwDerived.value(field, row)?.let(DwValues::text)

    @Test
    fun `a duration counts both endpoints`() {
        assertEquals("3", derived(duration, row("startDate" to "2026-03-12", "endDate" to "2026-03-14")))
    }

    @Test
    fun `a product of quantity and rate is a fixed two-decimal amount`() {
        assertEquals("3150.00", derived(amount, row("quantity" to "14", "rate" to "225")))
        assertEquals("1250.10", derived(amount, row("quantity" to "1", "rate" to "1250.10")))
    }

    @Test
    fun `a total sums the heads that were filled and skips the ones that were not`() {
        assertEquals(
            "1850.00",
            derived(totalCost, row("materialCost" to "1200", "labourCost" to "650")),
        )
    }
}
