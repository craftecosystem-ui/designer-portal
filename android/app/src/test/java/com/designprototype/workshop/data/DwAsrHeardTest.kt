package com.designprototype.workshop.data

import java.io.File
import java.nio.ByteBuffer
import java.nio.ByteOrder
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class DwAsrHeardTest {
    private val sound = listOf(floatArrayOf(0f, 0.5f), floatArrayOf(-0.5f, -1f))

    @Test
    fun anEmptyResultIsReadOnceMoreAndThenSaidPlainlyWithTheRecordingKept() {
        var readings = 0
        fun hear(first: Result<String>, second: Result<String>, heard: List<FloatArray> = sound): DwAsrHeard {
            readings = 0
            return dwAsrHeard(heard, first) {
                readings += 1
                second
            }
        }

        assertEquals(DwAsrHeard.Words("नमस्ते"), hear(Result.success(" नमस्ते "), Result.success("")))
        assertEquals("Words at the first reading need no second.", 0, readings)

        assertEquals(DwAsrHeard.Words("नमस्ते"), hear(Result.success(" "), Result.success("नमस्ते")))
        assertEquals(1, readings)

        assertEquals(DwAsrHeard.NothingUnderstood(sound, null), hear(Result.success(""), Result.success("")))
        assertEquals("The recording was read more than once more.", 1, readings)

        val stopped = Result.failure<String>(IllegalStateException("stopped"))
        assertEquals(DwAsrHeard.NothingUnderstood(sound, "stopped"), hear(stopped, stopped))
        assertEquals(DwAsrHeard.Words("नमस्ते"), hear(stopped, Result.success("नमस्ते")))

        assertEquals(DwAsrHeard.NothingRecorded, hear(Result.success(""), Result.success(""), emptyList()))
        assertEquals(0, readings)
    }

    @Test
    fun theKeptRecordingIsAWaveFileWithEverySample() {
        val file = File.createTempFile("dictation", ".wav")
        dwWriteDictationWave(sound, 16_000, file)
        val wave = ByteBuffer.wrap(file.readBytes()).order(ByteOrder.LITTLE_ENDIAN)
        assertTrue(file.delete())
        assertEquals("RIFF", String(wave.array(), 0, 4))
        assertEquals("WAVE", String(wave.array(), 8, 4))
        assertEquals(wave.limit() - 8, wave.getInt(4))
        assertEquals(16_000, wave.getInt(24))
        assertEquals(8, wave.getInt(40))
        assertArrayEquals(
            shortArrayOf(0, 16_384, -16_384, -32_768),
            ShortArray(4) { wave.getShort(44 + it * 2) },
        )
    }
}
