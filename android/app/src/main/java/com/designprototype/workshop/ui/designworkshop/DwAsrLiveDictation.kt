package com.designprototype.workshop.ui.designworkshop

import android.content.Context
import com.craftecosystem.speech.SpeechEngine
import com.craftecosystem.speech.SpeechSettings
import com.craftecosystem.speech.SpeechUpdate
import com.craftecosystem.speech.SpokenWord
import com.craftecosystem.speech.spokenText
import com.designprototype.workshop.data.DwAsrHeard
import com.designprototype.workshop.data.DwAsrModelStatus
import com.designprototype.workshop.data.attempt
import com.designprototype.workshop.data.dwAsrHeard
import com.designprototype.workshop.data.dwAsrModelMayLoad
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File

private const val LIVE_LIMIT_MILLIS = 4 * 60 * 1000L

private const val LIVE_BLOCK_SAMPLES = 1_600

private class LiveText {
    private val settled = mutableListOf<SpokenWord>()

    private var draft = ""

    fun take(update: SpeechUpdate): String {
        settled += update.settled
        update.draft?.let { draft = it }
        return listOf(settledText(), draft).filter { it.isNotEmpty() }.joinToString(" ")
    }

    fun settledText(): String = spokenText(settled)
}

internal suspend fun dwAsrLiveDictation(
    context: Context,
    status: DwAsrModelStatus,
    languageTag: String,
    recorder: DwAsrPcmRecorder,
    onStopped: () -> Unit,
    onText: (String) -> Unit,
): DwAsrHeard = coroutineScope {
    val sound = Channel<FloatArray>(Channel.UNLIMITED)
    val kept = mutableListOf<FloatArray>()
    val capture = launch(Dispatchers.IO) {
        try {
            recorder.readBlocks(LIVE_LIMIT_MILLIS, LIVE_BLOCK_SAMPLES) {
                kept += it
                sound.trySend(it)
            }
        } finally {
            sound.close()
            recorder.stop()
        }
        withContext(Dispatchers.Main) { onStopped() }
    }
    withContext(Dispatchers.Default) {
        val opened = attempt { openedModel(context, status, languageTag) }
        try {
            val first = attempt {
                val (engine, settings) = opened.getOrThrow()
                readLive(engine, settings, sound, onText)
            }
            if (first.isFailure) recorder.requestStop()
            capture.join()
            ensureActive()
            dwAsrHeard(kept, first) {
                attempt {
                    val (engine, settings) = opened.getOrThrow()
                    readWhole(engine, settings, kept)
                }
            }
        } finally {
            opened.getOrNull()?.first?.close()
        }
    }
}

internal fun dwAsrHeardWhole(samples: FloatArray, outcome: DwAsrSpeechModel.Outcome): DwAsrHeard {
    val result = when (outcome) {
        is DwAsrSpeechModel.Outcome.Text -> Result.success(outcome.text)
        is DwAsrSpeechModel.Outcome.Refused -> Result.failure(IllegalStateException(outcome.detail))
    }
    return dwAsrHeard(listOf(samples), result) { result }
}

private fun openedModel(
    context: Context,
    status: DwAsrModelStatus,
    languageTag: String,
): Pair<SpeechEngine, SpeechSettings> {
    val model = status.model
    val head = model?.headFor(languageTag)
    check(model != null && head != null && dwAsrModelMayLoad(status)) {
        "the speech model on this phone does not write this language"
    }
    val folder = dwAsrModelDir(context, model.modelId)
    val engine = SpeechEngine(File(folder, head.graphFileName), File(folder, head.voiceFileName.orEmpty()))
    return engine to SpeechSettings(head.engineLanguage.orEmpty())
}

private suspend fun readLive(
    engine: SpeechEngine,
    settings: SpeechSettings,
    sound: Channel<FloatArray>,
    onText: (String) -> Unit,
): String {
    val heard = LiveText()
    val whole = attempt {
        engine.live(settings).use { live ->
            for (block in sound) {
                val text = heard.take(live.push(block))
                withContext(Dispatchers.Main) { onText(text) }
            }
            heard.take(live.finish())
        }
    }
    return whole.getOrElse { failure -> heard.settledText().ifEmpty { throw failure } }
}

private fun readWhole(engine: SpeechEngine, settings: SpeechSettings, sound: List<FloatArray>): String {
    val heard = LiveText()
    return engine.recording(settings).use { recording ->
        sound.forEach { recording.push(it) }
        recording.finish()
        while (true) heard.take(recording.next() ?: break)
        heard.settledText()
    }
}
