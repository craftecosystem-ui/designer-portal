package com.designprototype.workshop.data

import com.designprototype.workshop.data.DwSketchRectify.RECTIFY_MAX_EDGE_PX
import com.designprototype.workshop.data.DwSketchRectify.bilinearSample
import com.designprototype.workshop.data.DwSketchRectify.makePlate
import com.designprototype.workshop.data.DwSketchRectify.rectifiedSize
import com.designprototype.workshop.data.DwSketchRectify.rectifyHomography
import com.designprototype.workshop.data.DwSketchRectify.rectifyPlane
import com.designprototype.workshop.data.DwSketchRectify.sauvolaWindow
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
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
}
