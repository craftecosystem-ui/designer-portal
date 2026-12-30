package com.craftecosystem.speech.trial

import android.os.Process
import android.os.SystemClock
import com.craftecosystem.speech.LiveSpeech
import com.craftecosystem.speech.RecordedSpeech
import com.craftecosystem.speech.SpeechUpdate
import com.craftecosystem.speech.SpokenWord
import com.craftecosystem.speech.spokenText
import java.io.File
import java.util.Locale

data class TrialFigures(
    val mode: String,
    val audioSeconds: Double,
    val wallSeconds: Double,
    val processorSeconds: Double,
    val firstTextSeconds: Double?,
    val longestStepSeconds: Double,
    val finishSeconds: Double,
    val peakMegabytes: Long,
) {
    fun line(): String = String.format(
        Locale.ROOT,
        "mode=%s audio=%.2fs wall=%.2fs processor=%.2fs processorPerAudio=%.3f firstText=%s longestStep=%.3fs finish=%.3fs peak=%dMB",
        mode, audioSeconds, wallSeconds, processorSeconds, processorSeconds / audioSeconds,
        firstTextSeconds?.let { String.format(Locale.ROOT, "%.2fs", it) } ?: "none",
        longestStepSeconds, finishSeconds, peakMegabytes,
    )
}

fun memoryMegabytes(field: String): Long = File("/proc/self/status").readLines()
    .first { it.startsWith("$field:") }
    .filter(Char::isDigit).toLong() * 1024 / 1_000_000

class TrialRun(private val mode: String, private val onText: (String) -> Unit) {
    private val settled = mutableListOf<SpokenWord>()
    private var draft = ""
    private val begun = SystemClock.elapsedRealtimeNanos()
    private val processor = Process.getElapsedCpuTime()
    private var samples = 0L
    private var firstText: Double? = null
    private var longestStep = 0.0
    private var finish = 0.0

    private fun since(start: Long) = (SystemClock.elapsedRealtimeNanos() - start) / 1e9

    private fun take(update: SpeechUpdate) {
        settled += update.settled
        update.draft?.let { draft = it }
        val text = listOf(spokenText(settled), draft).filter { it.isNotEmpty() }.joinToString(" ")
        if (firstText == null && text.isNotEmpty()) firstText = since(begun)
        onText(text)
    }

    fun step(live: LiveSpeech, pcm: FloatArray, count: Int = pcm.size) {
        val start = SystemClock.elapsedRealtimeNanos()
        take(live.push(pcm, count))
        samples += count
        longestStep = maxOf(longestStep, since(start))
    }

    fun end(live: LiveSpeech): TrialFigures {
        val start = SystemClock.elapsedRealtimeNanos()
        take(live.finish())
        finish = since(start)
        return figures()
    }

    fun live(live: LiveSpeech, pcm: FloatArray, asSpoken: Boolean): TrialFigures {
        val block = TRIAL_RATE / 10
        var at = 0
        while (at < pcm.size) {
            val end = minOf(at + block, pcm.size)
            if (asSpoken) {
                val early = end.toDouble() / TRIAL_RATE - since(begun)
                if (early > 0) Thread.sleep((early * 1000).toLong())
            }
            step(live, pcm.copyOfRange(at, end))
            at = end
        }
        return end(live)
    }

    fun recording(recording: RecordedSpeech, pcm: FloatArray): TrialFigures {
        recording.push(pcm)
        samples = pcm.size.toLong()
        recording.finish()
        while (true) take(recording.next() ?: break)
        return figures()
    }

    private fun figures() = TrialFigures(
        mode = mode,
        audioSeconds = samples.toDouble() / TRIAL_RATE,
        wallSeconds = since(begun),
        processorSeconds = (Process.getElapsedCpuTime() - processor) / 1000.0,
        firstTextSeconds = firstText,
        longestStepSeconds = longestStep,
        finishSeconds = finish,
        peakMegabytes = memoryMegabytes("VmHWM"),
    )
}
