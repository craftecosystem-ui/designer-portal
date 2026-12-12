package com.designprototype.workshop.report

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class ChartLabelSizeTest {

    private val a4FigurePx = pixelsForMm((210.0 - 50.0) * 0.74)

    private val bars = ChartBlock(
        kind = ChartKind.BAR,
        series = listOf("Accepted" to 12.0, "Revise and resubmit" to 1.0, "Rejected" to 4.0),
        unit = "prototypes",
    )

    private val costs = ChartBlock(
        kind = ChartKind.HORIZONTAL_BAR,
        series = listOf("Material" to 1200.0, "Labour" to 650.0, "Packaging" to 90.0),
        unit = "INR",
    )

    @Test
    fun `every chart kind still renders at the report width`() {
        for (block in listOf(bars, costs, bars.copy(kind = ChartKind.PIE), bars.copy(kind = ChartKind.DONUT), bars.copy(kind = ChartKind.LINE))) {
            val figure = renderChartPng(block, ReportTheme(), a4FigurePx)
            assertTrue("${block.kind} produced no bytes", figure.png.isNotEmpty())
            val (boxW, boxH) = chartPixelBox(block, a4FigurePx, block.series.size)
            assertEquals(boxW, figure.widthPx)
            assertEquals(boxH, figure.heightPx)
        }
    }

    @Test
    fun `an empty figure still renders`() {
        val figure = renderChartPng(ChartBlock(kind = ChartKind.BAR), ReportTheme(), a4FigurePx)
        assertTrue(figure.png.isNotEmpty())
    }
}
