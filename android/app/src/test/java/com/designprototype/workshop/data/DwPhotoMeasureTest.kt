package com.designprototype.workshop.data

import com.designprototype.workshop.data.DwPhotoMeasure.applyHomography
import com.designprototype.workshop.data.DwPhotoMeasure.convertLength
import com.designprototype.workshop.data.DwPhotoMeasure.measureByRectification
import com.designprototype.workshop.data.DwPhotoMeasure.measureBySameScale
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.pow

class DwPhotoMeasureTest {

    private val tilt = DwHomography(1.2, 0.15, 300.0, 0.05, 1.1, 250.0, 0.0004, 0.0002, 1.0)

    private val a4 = DwKnownRectangle(width = 210.0, height = 297.0, unit = "mm")

    private val a4Corners = listOf(
        DwPoint(0.0, 0.0),
        DwPoint(210.0, 0.0),
        DwPoint(210.0, 297.0),
        DwPoint(0.0, 297.0),
    )

    private fun projectAll(h: DwHomography, points: List<DwPoint>): List<DwPoint> =
        points.map { applyHomography(h, it) }

    private fun assertCloseTo(expected: Double, actual: Double, digits: Int, what: String = "") {
        assertEquals(what, expected, actual, 0.5 * 10.0.pow(-digits))
    }

    private fun measured(result: DwMeasureResult): DwMeasureResult.Measurement = when (result) {
        is DwMeasureResult.Measurement -> result
        is DwMeasureResult.Refusal -> throw AssertionError("expected a measurement, got: ${result.reason}")
    }

    @Test
    fun `an exact scale of two returns exactly twice the reference length`() {
        val result = measured(
            measureBySameScale(
                reference = DwScaleReference(DwPoint(100.0, 100.0), DwPoint(300.0, 100.0), 100.0, "mm"),
                target = DwSegment(DwPoint(100.0, 400.0), DwPoint(500.0, 400.0)),
            )
        )
        assertEquals(200.0, result.value, 0.0)
        assertEquals(200.0, result.referencePixels, 0.0)
        assertEquals(400.0, result.targetPixels, 0.0)
        assertEquals(DwPhotoMeasure.METHOD_SCALE, result.method)
        assertEquals("mm", result.unit)
    }

    @Test
    fun `a length measured across a known tilt comes back to a micron`() {
        val imaged = projectAll(tilt, a4Corners)
        val (targetFrom, targetTo) = projectAll(tilt, listOf(DwPoint(30.0, 40.0), DwPoint(150.0, 140.0)))

        val result = measured(
            measureByRectification(
                corners = imaged,
                rectangle = a4,
                target = DwSegment(targetFrom, targetTo),
            )
        )
        assertEquals(DwPhotoMeasure.METHOD_RECTIFIED, result.method)
        assertEquals("mm", result.unit)
        assertCloseTo(156.20499351813308, result.value, 6)
        assertTrue(result.uncertainty.isFinite())
        assertTrue(result.uncertainty > 0.0)
    }

    @Test
    fun `NaN and Infinity in, refusal out - never a finite-looking answer`() {
        val poisoned = measureBySameScale(
            reference = DwScaleReference(DwPoint(Double.NaN, 0.0), DwPoint(200.0, 0.0), 100.0, "mm"),
            target = DwSegment(DwPoint(0.0, 50.0), DwPoint(400.0, 50.0)),
        )
        assertTrue(poisoned is DwMeasureResult.Refusal)

        val infinite = measureByRectification(
            corners = listOf(
                DwPoint(0.0, 0.0),
                DwPoint(Double.POSITIVE_INFINITY, 0.0),
                DwPoint(400.0, 500.0),
                DwPoint(0.0, 500.0),
            ),
            rectangle = a4,
            target = DwSegment(DwPoint(10.0, 10.0), DwPoint(20.0, 20.0)),
        )
        assertTrue(infinite is DwMeasureResult.Refusal)
    }

    @Test
    fun `converts between the units a registry length field can declare`() {
        assertCloseTo(100.0, convertLength(1.0, "m", "cm")!!, 12)
        assertCloseTo(25.0, convertLength(250.0, "mm", "cm")!!, 12)
        assertCloseTo(25.4, convertLength(1.0, "in", "mm")!!, 12)
        assertCloseTo(12.0, convertLength(30.48, "cm", "in")!!, 12)
        assertEquals(7.0, convertLength(7.0, "cm", "cm")!!, 0.0)
    }
}
