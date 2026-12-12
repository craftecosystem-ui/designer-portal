package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.nio.ByteBuffer

class DwQrLiveFrameTest {

    private val white: Byte = -1

    private val dark: Byte = 0

    private fun planeWithSymbol(
        symbol: DwQrSymbol,
        width: Int,
        height: Int,
        rowStride: Int,
        scale: Int,
        quiet: Int = 4,
    ): ByteBuffer {
        val bytes = ByteArray(rowStride * height) { white }
        val extent = (symbol.size + quiet * 2) * scale
        val originX = (width - extent) / 2
        val originY = (height - extent) / 2
        require(originX >= 0 && originY >= 0) { "the symbol does not fit in this plane" }
        for (moduleRow in 0 until symbol.size) {
            for (moduleColumn in 0 until symbol.size) {
                if (!symbol.matrix[moduleRow][moduleColumn]) continue
                val top = originY + (moduleRow + quiet) * scale
                val left = originX + (moduleColumn + quiet) * scale
                for (y in top until top + scale) {
                    for (x in left until left + scale) {
                        bytes[y * rowStride + x] = dark
                    }
                }
            }
        }
        return ByteBuffer.wrap(bytes)
    }

    @Test
    fun `a live frame of a card this app prints is read back as the record it names`() {
        val encoded = encodeWorkshopCode(DwWorkshopRecordType.PROTOTYPE, "cmsvfnb4y0001qq1bzd2g48lq")
        assertTrue("the fixture must be a real code, or this test asserts nothing", encoded is DwEncodeResult.Ok)
        val code = (encoded as DwEncodeResult.Ok).code
        val symbol = DwQrEncode.encode(code, DwQrEccLevel.Q)

        val width = 1280
        val height = 720
        val rowStride = width + 48
        val scale = 8
        val plane = planeWithSymbol(symbol, width, height, rowStride, scale)

        val reticle = dwQrReticleFraction(1080, 1920)!!
        val displayed = DwQrCrop(0, 0, width, height)
        val crop = dwQrCropInBuffer(reticle, displayed, 0, width, height)
        assertNotNull("the reticle must produce a crop at this resolution", crop)
        crop!!

        val extent = (symbol.size + 8) * scale
        assertTrue(
            "the fixture symbol ($extent px) must fit inside the crop (${crop.width} px)",
            extent <= crop.width && extent <= crop.height,
        )

        val decoder = DwQrLiveDecoder()
        val buffer = decoder.luminanceBuffer(crop.width * crop.height)
        assertTrue(dwQrCompactLuminance(plane, rowStride, 1, crop, buffer))

        val text = decoder.decode(buffer, crop.width, crop.height)
        assertEquals("the live path must read back exactly what was printed", code, text)

        val parsed = decodeWorkshopCode(text)
        assertTrue("the shipping parser must accept it", parsed is DwDecodeResult.Ok)
        assertEquals(
            DwWorkshopCodeRef(DwWorkshopRecordType.PROTOTYPE, "cmsvfnb4y0001qq1bzd2g48lq"),
            (parsed as DwDecodeResult.Ok).ref,
        )
    }

    @Test
    fun `a sighting inside the drawn box is accepted and one outside it is refused`() {
        val reticle = dwQrReticleFraction(1080, 2337)!!
        val displayed = DwQrCrop(0, 72, 1280, 576)
        val rotation = 90
        val bufferWidth = 1280
        val bufferHeight = 720
        val frameWidth = dwQrUprightWidth(bufferWidth, bufferHeight, rotation)
        val frameHeight = dwQrUprightHeight(bufferWidth, bufferHeight, rotation)
        val box = dwQrReticleInUprightFrame(reticle, displayed, rotation, bufferWidth, bufferHeight)!!

        val centreX = ((box.left + box.right) / 2f * frameWidth).toInt()
        val centreY = ((box.top + box.bottom) / 2f * frameHeight).toInt()
        assertTrue(
            "a code in the middle of the drawn box must read",
            dwQrSightingInReticle(DwQrCrop(centreX - 80, centreY - 80, 160, 160), frameWidth, frameHeight, box),
        )

        val aboveY = (box.top * frameHeight).toInt() / 2
        assertFalse(
            "a code well outside the drawn box must not be used",
            dwQrSightingInReticle(DwQrCrop(centreX - 40, aboveY - 40, 80, 80), frameWidth, frameHeight, box),
        )
    }
}
