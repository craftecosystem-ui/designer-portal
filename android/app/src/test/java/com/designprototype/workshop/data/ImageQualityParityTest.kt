package com.designprototype.workshop.data

import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.ceil
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min

class ImageQualityParityTest {

    private fun seededRandom(seed: Int): () -> Double {
        var state = seed
        return {
            state += 0x6d2b79f5
            var t = state
            t = (t xor (t ushr 15)) * (t or 1)
            t = t xor (t + (t xor (t ushr 7)) * (t or 61))
            ((t xor (t ushr 14)).toLong() and 0xFFFFFFFFL).toDouble() / 4294967296.0
        }
    }

    private fun plane(width: Int, height: Int, fill: (Int, Int) -> Double): GreyPlane {
        val data = ByteArray(width * height)
        for (y in 0 until height) {
            for (x in 0 until width) {
                data[y * width + x] = DwImageQuality.clampToByte(fill(x, y)).toByte()
            }
        }
        return GreyPlane(data, width, height)
    }

    private fun checkerboard(width: Int, height: Int, cell: Int, amplitude: Double = 255.0): GreyPlane {
        val mid = 128 - amplitude / 2
        return plane(width, height) { x, y ->
            if ((x / cell + y / cell) % 2 == 0) mid + amplitude else mid
        }
    }

    private fun pinkNoise(width: Int, height: Int, seed: Int, amplitude: Double = 1.0): GreyPlane {
        val random = seededRandom(seed)
        val field = DoubleArray(width * height)
        for (octave in 0 until 7) {
            val step = 1 shl (6 - octave)
            val weight = 1.0 / (octave + 1)
            val cols = ceil(width.toDouble() / step).toInt() + 2
            val rows = ceil(height.toDouble() / step).toInt() + 2
            val grid = DoubleArray(cols * rows)
            for (index in grid.indices) grid[index] = random() * 2 - 1
            for (y in 0 until height) {
                val gy = y.toDouble() / step
                val y0 = floor(gy).toInt()
                val fy = gy - y0
                for (x in 0 until width) {
                    val gx = x.toDouble() / step
                    val x0 = floor(gx).toInt()
                    val fx = gx - x0
                    val a = grid[y0 * cols + x0]
                    val b = grid[y0 * cols + x0 + 1]
                    val c = grid[(y0 + 1) * cols + x0]
                    val d = grid[(y0 + 1) * cols + x0 + 1]
                    val top = a + (b - a) * fx
                    val bottom = c + (d - c) * fx
                    field[y * width + x] += (top + (bottom - top) * fy) * weight
                }
            }
        }
        var lowest = Double.POSITIVE_INFINITY
        var highest = Double.NEGATIVE_INFINITY
        for (value in field) {
            if (value < lowest) lowest = value
            if (value > highest) highest = value
        }
        val span = if (highest - lowest == 0.0) 1.0 else highest - lowest
        return plane(width, height) { x, y ->
            val normalised = (field[y * width + x] - lowest) / span
            128 + (normalised - 0.5) * 255 * amplitude
        }
    }

    private fun boxBlur(source: GreyPlane, radius: Int, passes: Int = 3): GreyPlane {
        var current = source
        repeat(passes) {
            val previous = current
            val horizontal = plane(previous.width, previous.height) { x, y ->
                var total = 0.0
                var count = 0
                for (offset in -radius..radius) {
                    val sx = min(previous.width - 1, max(0, x + offset))
                    total += previous.at(y * previous.width + sx)
                    count += 1
                }
                total / count
            }
            current = plane(horizontal.width, horizontal.height) { x, y ->
                var total = 0.0
                var count = 0
                for (offset in -radius..radius) {
                    val sy = min(horizontal.height - 1, max(0, y + offset))
                    total += horizontal.at(sy * horizontal.width + x)
                    count += 1
                }
                total / count
            }
        }
        return current
    }

    private val w = DwImageQuality.WORK_EDGE_PX
    private val h = (DwImageQuality.WORK_EDGE_PX * 3) / 4

    private val photo1337 by lazy { pinkNoise(w, h, 1337) }
    private val photo90210 by lazy { pinkNoise(w, h, 90210) }
    private val photo4242 by lazy { pinkNoise(w, h, 4242) }

    private data class Expected(
        val name: String,
        val blur: Double,
        val contrast: Double,
        val hash: String,
    )

    private fun corpus(): List<Pair<GreyPlane, Expected>> = listOf(
        photo1337 to Expected("photoLike1337", 732.5529829106159, 32.229153849095134, "2d6e6ac2791892f3"),
        photo90210 to Expected("photoLike90210", 806.5892936902629, 33.34959800281591, "5958694b6cc9321a"),
        boxBlur(photo1337, 1) to Expected("photoLike1337~blur1", 5.12099460738263, 31.024224978594177, "2c6e6ac2791892f3"),
        boxBlur(photo1337, 2) to Expected("photoLike1337~blur2", 2.3568486632858896, 30.495622857836608, "2c6e6ac2791892f3"),
        boxBlur(photo1337, 4) to Expected("photoLike1337~blur4", 1.7608962234124659, 29.579512471313027, "2c6e6ac2795892f3"),
        boxBlur(photo90210, 4) to Expected("photoLike90210~blur4", 1.7676937445493062, 30.414872434269903, "5958694b6cc9321a"),
        boxBlur(photo1337, 1, 1) to Expected("photoLike1337~blur1pass1", 27.031373933318086, 31.391714588100665, "2c6e6ac2791892f3"),
        pinkNoise(w, h, 1337, 0.28) to Expected("lowContrastSharp", 58.98379410390244, 9.028137798849546, "2c6e6ac2595812b3"),
        checkerboard(w, h, 8) to Expected("checkerboard8", 40106.18433651185, 127.5, "a5a54a4aa5a54a4a"),
        checkerboard(w, h, 4) to Expected("checkerboard4", 97062.01518867801, 127.5, "1000100010001000"),
        photo4242 to Expected("photoLike4242", 787.4453147556668, 35.765915797114154, "565656512565e9b2"),
        DwImageQuality.resampleGrey(photo4242, w / 2, h / 2) to
            Expected("photoLike4242~half", 455.9233646215381, 35.21001280181453, "565656512565e9b2"),
        pinkNoise(12, 9, 7) to Expected("tiny12x9seed7", 11801.199183673469, 55.5976962088461, "2c90d44e6e0c4f4d"),
    )

    @Test
    fun `every measurement in the shared case table matches the web`() {
        val differences = mutableListOf<String>()
        for ((image, expected) in corpus()) {
            val blur = DwImageQuality.laplacianVariance(image)
            val contrast = DwImageQuality.contrastStdDev(image)
            val hash = DwImageQuality.differenceHash(image)
            if (kotlin.math.abs(blur - expected.blur) > 1e-9) {
                differences += "${expected.name}: blur ${expected.blur} (web) vs $blur (kotlin)"
            }
            if (kotlin.math.abs(contrast - expected.contrast) > 1e-9) {
                differences += "${expected.name}: contrast ${expected.contrast} (web) vs $contrast (kotlin)"
            }
            if (hash != expected.hash) {
                differences += "${expected.name}: hash ${expected.hash} (web) vs $hash (kotlin)"
            }
        }
        assertEquals("${differences.size} of ${corpus().size * 3} measurements differ:\n" +
            differences.joinToString("\n"), 0, differences.size)
    }

    @Test
    fun `a sharp but low-contrast photograph is never called blurred`() {
        val flat = pinkNoise(w, h, 1337, 0.28)
        val blur = DwImageQuality.laplacianVariance(flat)
        val contrast = DwImageQuality.contrastStdDev(flat)

        assertTrue("blur $blur must be below the floor for this to be a real trap", blur < DwImageQuality.BLUR_VARIANCE_FLOOR)
        assertTrue("contrast $contrast must be below the guard", contrast < DwImageQuality.MIN_CONTRAST_STDDEV)
        assertFalse(DwImageQuality.isBlurred(blur, contrast))
    }

    @Test
    fun `the contrast guard does not swallow a genuinely blurred photograph`() {
        val soft = boxBlur(photo1337, 4)
        val blur = DwImageQuality.laplacianVariance(soft)
        val contrast = DwImageQuality.contrastStdDev(soft)
        assertTrue(contrast > DwImageQuality.MIN_CONTRAST_STDDEV)
        assertTrue(DwImageQuality.isBlurred(blur, contrast))
    }
}
