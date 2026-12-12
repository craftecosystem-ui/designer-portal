package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.report.BulletListBlock
import com.designprototype.workshop.report.CalloutBlock
import com.designprototype.workshop.report.CoverBlock
import com.designprototype.workshop.report.HeadingBlock
import com.designprototype.workshop.report.KeyValueBlock
import com.designprototype.workshop.report.MetricRowBlock
import com.designprototype.workshop.report.PageBreakBlock
import com.designprototype.workshop.report.PageSize
import com.designprototype.workshop.report.ParagraphBlock
import com.designprototype.workshop.report.Run
import com.designprototype.workshop.report.SignatureBlock
import com.designprototype.workshop.report.SpacerBlock
import com.designprototype.workshop.report.TableBlock
import com.designprototype.workshop.report.TableColumn
import com.designprototype.workshop.report.TocBlock
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class DwReportPaginationTest {

    private val page = 1000f

    private fun block(
        blockIndex: Int,
        heightPx: Float,
        gapBeforePx: Float = 0f,
        breakBefore: Boolean = false,
        keepWithNext: Boolean = false,
        splittable: Boolean = false,
        breakOffsetsPx: List<Float> = emptyList(),
        repeatHeaderPx: Float = 0f,
        preferWhole: Boolean = false,
        isCover: Boolean = false,
    ) = FlowItem(
        blockIndex = blockIndex,
        heightPx = heightPx,
        gapBeforePx = gapBeforePx,
        breakBefore = breakBefore,
        keepWithNext = keepWithNext,
        splittable = splittable,
        breakOffsetsPx = breakOffsetsPx,
        repeatHeaderPx = repeatHeaderPx,
        preferWhole = preferWhole,
        isCover = isCover,
    )

    @Test
    fun `every block reaches a page, and nothing is abandoned`() {
        val items = listOf(
            block(0, 1100f, isCover = true),
            block(1, 80f, keepWithNext = true),
            block(2, 2400f, splittable = true, breakOffsetsPx = listOf(300f, 700f, 1100f, 1500f, 1900f, 2300f)),
            block(3, 3000f),
            block(4, 120f, breakBefore = true),
            block(5, 700f, splittable = true, preferWhole = true, breakOffsetsPx = listOf(350f)),
            block(6, 260f, gapBeforePx = 18f),
        )
        val packed = packPages(items, PageBudget(page, 1150f))

        val placed = packed.pages.flatMap { p -> p.slices.map { it.blockIndex } }.toSortedSet().toList()
        assertEquals(listOf(0, 1, 2, 3, 4, 5, 6), placed)
        assertEquals(emptyList<Int>(), packed.abandoned)
        for (p in packed.pages) assertTrue(p.usedPx <= p.capacityPx + 0.5f)
    }
}
