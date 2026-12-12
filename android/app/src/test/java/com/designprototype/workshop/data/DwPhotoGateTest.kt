package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DwPhotoGateTest {

    private fun goodPhotograph(
        blurScore: Double = 740.0,
        contrast: Double = 48.0,
        width: Int = 4000,
        height: Int = 3000,
        perceptualHash: String = "a5a54a4aa5a54a4a",
    ) = ImageMeasurement(
        width = width,
        height = height,
        blurScore = blurScore,
        contrast = contrast,
        perceptualHash = perceptualHash,
        elapsedMs = 120,
    )

    @Test
    fun `a sharp photograph nothing matches is admitted with nothing said about it`() {
        val verdict = DwPhotoGate.judge(goodPhotograph())
        assertTrue(verdict.admitted)
        assertTrue(verdict.faults.isEmpty())
    }

    @Test
    fun `a blurred photograph is refused, and the sentence carries the reading and the floor`() {
        val verdict = DwPhotoGate.judge(goodPhotograph(blurScore = 42.4, contrast = 31.0))
        assertFalse(verdict.admitted)
        assertEquals(1, verdict.faults.size)
        val fault = verdict.faults.single()
        assertEquals(DwPhotoGate.GateFaultKind.BLUR, fault.kind)
        assertEquals(QualityFlag.BLUR, fault.flag)
        assertEquals(QualitySeverity.MEDIUM, fault.severity)
        assertEquals(
            "the sharpness reading was 42 against a floor of 60, so it is out of focus or the camera " +
                "moved. Hold still, tap the subject to focus, and take it again.",
            fault.message,
        )
    }

    @Test
    fun `a sharp photograph of a flat subject is admitted even though it scores under the blur floor`() {
        val flat = goodPhotograph(blurScore = 58.98, contrast = 9.03)
        assertTrue(flat.blurScore < DwImageQuality.BLUR_VARIANCE_FLOOR)
        assertTrue(flat.contrast < DwImageQuality.MIN_CONTRAST_STDDEV)
        val verdict = DwPhotoGate.judge(flat)
        assertTrue(verdict.admitted)
        assertTrue(verdict.faults.isEmpty())
    }
}
