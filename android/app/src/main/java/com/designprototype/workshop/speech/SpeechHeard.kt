package com.designprototype.workshop.speech

import android.content.Context
import com.designprototype.workshop.data.Naming
import com.designprototype.workshop.data.attempt
import java.io.File
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.time.Instant
import java.util.UUID

sealed interface SpeechHeard {
    data class Words(val text: String) : SpeechHeard

    data class NothingUnderstood(val sound: List<FloatArray>, val failure: Throwable?) : SpeechHeard

    data object NothingRecorded : SpeechHeard
}

fun speechHeard(
    sound: List<FloatArray>,
    first: Result<String>,
    readAgain: () -> Result<String>,
): SpeechHeard {
    first.getOrNull()?.trim()?.takeIf { it.isNotEmpty() }?.let { return SpeechHeard.Words(it) }
    if (sound.sumOf { it.size } == 0) return SpeechHeard.NothingRecorded
    val again = readAgain()
    again.getOrNull()?.trim()?.takeIf { it.isNotEmpty() }?.let { return SpeechHeard.Words(it) }
    return SpeechHeard.NothingUnderstood(sound, again.exceptionOrNull() ?: first.exceptionOrNull())
}

fun writeSpeechWave(sound: List<FloatArray>, target: File) {
    val bytes = sound.sumOf { it.size } * 2
    val wave = ByteBuffer.allocate(44 + bytes).order(ByteOrder.LITTLE_ENDIAN)
    wave.put("RIFF".toByteArray()).putInt(36 + bytes).put("WAVEfmt ".toByteArray()).putInt(16)
        .putShort(1).putShort(1).putInt(SPEECH_SAMPLE_RATE).putInt(SPEECH_SAMPLE_RATE * 2)
        .putShort(2).putShort(16).put("data".toByteArray()).putInt(bytes)
    sound.forEach { block ->
        block.forEach { wave.putShort((it * 32_768f).toInt().coerceIn(-32_768, 32_767).toShort()) }
    }
    target.writeBytes(wave.array())
}

fun speechRecordingName(at: Instant): String =
    Naming.fileName(what = "Recording", ext = "wav", date = at, time = true, subject = "Dictation")

private const val KEPT_FOR_MILLIS = 24L * 60L * 60L * 1000L

private fun keptRecordings(context: Context) = File(context.applicationContext.cacheDir, "speech-kept")

internal fun keepRecording(context: Context, sound: List<FloatArray>): File? = attempt {
    val folder = keptRecordings(context)
    check(folder.isDirectory || folder.mkdirs())
    File(folder, "dictation-${UUID.randomUUID()}.wav").also { writeSpeechWave(sound, it) }
}.getOrNull()

internal fun sweepKeptRecordings(context: Context) {
    val oldest = System.currentTimeMillis() - KEPT_FOR_MILLIS
    keptRecordings(context).listFiles().orEmpty()
        .filter { it.lastModified() < oldest }
        .forEach { old -> val _ = attempt { old.delete() } }
}
