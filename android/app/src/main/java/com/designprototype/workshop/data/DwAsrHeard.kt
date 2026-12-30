package com.designprototype.workshop.data

import java.io.File
import java.nio.ByteBuffer
import java.nio.ByteOrder

sealed interface DwAsrHeard {
    data class Words(val text: String) : DwAsrHeard

    data class NothingUnderstood(val sound: List<FloatArray>, val failure: String?) : DwAsrHeard

    data object NothingRecorded : DwAsrHeard
}

const val DW_DICTATION_NOTHING_UNDERSTOOD: String =
    "Nothing was understood, so nothing was written. Your recording is still here."

const val DW_DICTATION_MODEL_STOPPED: String =
    "The speech model on this phone couldn't run. Your recording is still here. Speak again to try another way."

fun dwAsrHeard(
    sound: List<FloatArray>,
    first: Result<String>,
    readAgain: () -> Result<String>,
): DwAsrHeard {
    first.getOrNull()?.trim()?.takeIf { it.isNotEmpty() }?.let { return DwAsrHeard.Words(it) }
    if (sound.sumOf { it.size } == 0) return DwAsrHeard.NothingRecorded
    val again = readAgain()
    again.getOrNull()?.trim()?.takeIf { it.isNotEmpty() }?.let { return DwAsrHeard.Words(it) }
    val failure = again.exceptionOrNull() ?: first.exceptionOrNull()
    return DwAsrHeard.NothingUnderstood(sound, failure?.let { it.message ?: it.javaClass.simpleName })
}

fun dwWriteDictationWave(sound: List<FloatArray>, sampleRate: Int, target: File) {
    val bytes = sound.sumOf { it.size } * 2
    val wave = ByteBuffer.allocate(44 + bytes).order(ByteOrder.LITTLE_ENDIAN)
    wave.put("RIFF".toByteArray()).putInt(36 + bytes).put("WAVEfmt ".toByteArray()).putInt(16)
        .putShort(1).putShort(1).putInt(sampleRate).putInt(sampleRate * 2).putShort(2).putShort(16)
        .put("data".toByteArray()).putInt(bytes)
    sound.forEach { block ->
        block.forEach { wave.putShort((it * 32_768f).toInt().coerceIn(-32_768, 32_767).toShort()) }
    }
    target.writeBytes(wave.array())
}
