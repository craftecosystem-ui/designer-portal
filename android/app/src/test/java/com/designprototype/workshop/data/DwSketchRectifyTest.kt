package com.designprototype.workshop.data

import com.designprototype.workshop.data.DwSketchRectify.RECTIFY_MAX_EDGE_PX
import com.designprototype.workshop.data.DwSketchRectify.bilinearSample
import com.designprototype.workshop.data.DwSketchRectify.makePlate
import com.designprototype.workshop.data.DwSketchRectify.orderCorners
import com.designprototype.workshop.data.DwSketchRectify.rectifiedSize
import com.designprototype.workshop.data.DwSketchRectify.rectifyHomography
import com.designprototype.workshop.data.DwSketchRectify.rectifyPlane
import com.designprototype.workshop.data.DwSketchRectify.sauvolaThreshold
import com.designprototype.workshop.data.DwSketchRectify.sauvolaWindow
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

class DwSketchRectifyTest {

    private fun plane(width: Int, height: Int, value: (Int, Int) -> Double): GreyPlane {
        val data = ByteArray(width * height)
        for (y in 0 until height) {
            for (x in 0 until width) {
                data[y * width + x] = DwImageQuality.clampToByte(value(x, y)).toByte()
            }
        }
        return GreyPlane(data, width, height)
    }

    private fun at(target: GreyPlane, x: Int, y: Int): Int = target.at(y * target.width + x)

    private fun point(x: Double, y: Double) = DwPoint(x, y)

    private val tilt = DwHomography(
        1.1, 0.22, 140.0,
        0.13, 1.05, 90.0,
        0.00042, 0.00026, 1.0,
    )

    private fun project(p: DwPoint): DwPoint = DwPhotoMeasure.applyHomography(tilt, p)

    @Test
    fun `makes the reading-order bow-tie unrepresentable`() {
        val readingOrder = listOf(
            point(10.0, 10.0),
            point(200.0, 10.0),
            point(10.0, 150.0),
            point(200.0, 150.0),
        )
        val ordered = orderCorners(readingOrder)
        assertEquals(
            listOf(
                point(10.0, 10.0),
                point(200.0, 10.0),
                point(200.0, 150.0),
                point(10.0, 150.0),
            ),
            ordered,
        )

        var shoelace = 0.0
        for (index in 0 until 4) {
            val current = ordered!![index]
            val next = ordered[(index + 1) % 4]
            shoelace += current.x * next.y - next.x * current.y
        }
        assertEquals(190.0 * 140.0, abs(shoelace) / 2, 1e-6)
    }

    @Test
    fun `refuses corners that lie in a straight line`() {
        val collinear = listOf(
            point(0.0, 0.0),
            point(50.0, 50.0),
            point(100.0, 100.0),
            point(150.0, 150.0),
        )
        assertNull(rectifyHomography(collinear, 100, 100))
        assertNull(rectifyPlane(plane(20, 20) { _, _ -> 128.0 }, collinear, 100, 100))
        assertTrue(makePlate(plane(20, 20) { _, _ -> 128.0 }, collinear) is DwPlateResult.Refusal)
    }

    @Test
    fun `straightens a tilted rectangle back into a rectangle`() {
        val worldWidth = 200
        val worldHeight = 260
        val barTop = 100
        val barBottom = 130
        val worldCorners = listOf(
            point(0.0, 0.0),
            point(worldWidth - 1.0, 0.0),
            point(worldWidth - 1.0, worldHeight - 1.0),
            point(0.0, worldHeight - 1.0),
        )
        val marked = worldCorners.map(::project)

        val image = plane(700, 560) { _, _ -> 255.0 }
        var wy = 0.0
        while (wy < worldHeight) {
            if (wy >= barTop && wy <= barBottom) {
                var wx = 0.0
                while (wx < worldWidth) {
                    val p = project(point(wx, wy))
                    val px = DwPhotoMeasure.jsRound(p.x).toInt()
                    val py = DwPhotoMeasure.jsRound(p.y).toInt()
                    if (px in 0 until image.width && py in 0 until image.height) {
                        image.data[py * image.width + px] = 0
                    }
                    wx += 0.25
                }
            }
            wy += 0.25
        }

        val rectified = rectifyPlane(image, marked, worldWidth, worldHeight)!!
        fun darkFraction(row: Int): Double {
            var dark = 0
            for (x in 5 until worldWidth - 5) if (at(rectified, x, row) < 128) dark += 1
            return dark.toDouble() / (worldWidth - 10)
        }
        assertTrue(darkFraction(barTop + 8) > 0.95)
        assertTrue(darkFraction((barTop + barBottom) / 2) > 0.95)
        assertTrue(darkFraction(barBottom - 8) > 0.95)
        assertTrue(darkFraction(barTop - 20) < 0.05)
        assertTrue(darkFraction(barBottom + 20) < 0.05)
    }

    @Test
    fun `clamps the long edge to the ceiling`() {
        val huge = listOf(
            point(0.0, 0.0),
            point(4000.0, 0.0),
            point(4000.0, 3000.0),
            point(0.0, 3000.0),
        )
        val size = rectifiedSize(huge)!!
        assertEquals(RECTIFY_MAX_EDGE_PX, max(size.first, size.second))
        assertEquals(3000.0 / 4000.0, size.second.toDouble() / size.first, 0.01)
    }

    private class LampLitPage(val page: GreyPlane, val strokes: ByteArray)

    private fun lampLitPage(): LampLitPage {
        val width = 400
        val height = 200
        val paperReflectance = 0.92
        val inkReflectance = 0.38
        val strokes = ByteArray(width * height)
        val page = plane(width, height) { x, y ->
            val illumination = 70 + (185.0 * x) / (width - 1)
            val isStroke = x % 40 in 18..20 && y > 10 && y < height - 10
            if (isStroke) strokes[y * width + x] = 1
            illumination * (if (isStroke) inkReflectance else paperReflectance)
        }
        return LampLitPage(page, strokes)
    }

    private fun blackFraction(
        result: GreyPlane,
        mask: ByteArray,
        wanted: Int,
        fromX: Int,
        toX: Int,
    ): Double {
        var hits = 0
        var total = 0
        for (y in 0 until result.height) {
            for (x in fromX until toX) {
                val index = y * result.width + x
                if (mask[index].toInt() != wanted) continue
                total += 1
                if (result.at(index) < 128) hits += 1
            }
        }
        return if (total == 0) 0.0 else hits.toDouble() / total
    }

    @Test
    fun `the local method recovers the strokes at both ends and leaves the paper clean`() {
        val fixture = lampLitPage()
        val half = fixture.page.width / 2
        val local = sauvolaThreshold(fixture.page)

        assertTrue(blackFraction(local, fixture.strokes, 1, 0, half) > 0.9)
        assertTrue(blackFraction(local, fixture.strokes, 1, half, fixture.page.width) > 0.9)
        assertTrue(blackFraction(local, fixture.strokes, 0, 0, half) < 0.05)
        assertTrue(blackFraction(local, fixture.strokes, 0, half, fixture.page.width) < 0.05)
    }

    @Test
    fun `produces a bilevel plate by default and a grey one on request`() {
        val fixture = lampLitPage()
        val corners = listOf(
            point(5.0, 5.0),
            point(394.0, 5.0),
            point(394.0, 194.0),
            point(5.0, 194.0),
        )

        val lineArt = makePlate(fixture.page, corners)
        assertTrue(lineArt is DwPlateResult.Plate)
        val values = sortedSetOf<Int>()
        val lineArtPlane = (lineArt as DwPlateResult.Plate).plane
        for (index in 0 until lineArtPlane.data.size) values.add(lineArtPlane.at(index))
        assertEquals(listOf(0, 255), values.toList())

        val grey = makePlate(fixture.page, corners, DwPlateOptions(lineArt = false))
        assertTrue(grey is DwPlateResult.Plate)
        val greyValues = sortedSetOf<Int>()
        val greyPlane = (grey as DwPlateResult.Plate).plane
        for (index in 0 until greyPlane.data.size) greyValues.add(greyPlane.at(index))
        assertTrue(greyValues.size > 2)
    }
}
