package com.designprototype.workshop.ui

import com.designprototype.workshop.data.ProductCreateRequest
import com.designprototype.workshop.data.ToolCreateRequest
import org.junit.Assert.assertTrue
import org.junit.Test

class RecordMeasureFieldTest {

    @Test
    fun `every product dimension names a column the product request carries`() {
        val declared = ProductCreateRequest::class.java.declaredFields.map { it.name }.toSet()
        PRODUCT_MEASURE_DIMENSIONS.forEach { dimension ->
            assertTrue(
                "ProductCreateRequest has no `${dimension.column}` — the proposal would be dropped at save",
                dimension.column in declared,
            )
        }
    }

    @Test
    fun `every tool dimension names a column the tool request carries`() {
        val declared = ToolCreateRequest::class.java.declaredFields.map { it.name }.toSet()
        TOOL_MEASURE_DIMENSIONS.forEach { dimension ->
            assertTrue(
                "ToolCreateRequest has no `${dimension.column}` — the proposal would be dropped at save",
                dimension.column in declared,
            )
        }
    }

    @Test
    fun `the tool's unitless height column is never a measurement destination`() {
        assertTrue(
            "the tool form's unitless `height` must never be a measurement destination",
            TOOL_MEASURE_DIMENSIONS.none { it.column == "height" },
        )
        assertTrue(
            "the tool's unit-bearing `heightInches` should be one, now that the handset can send it",
            TOOL_MEASURE_DIMENSIONS.any { it.column == "heightInches" },
        )
    }
}
