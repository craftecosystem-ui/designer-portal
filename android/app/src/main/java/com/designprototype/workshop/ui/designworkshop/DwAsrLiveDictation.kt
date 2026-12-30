package com.designprototype.workshop.ui.designworkshop

import android.content.Context
import android.os.SystemClock
import com.craftecosystem.speech.SpeechEngine
import com.craftecosystem.speech.SpeechSettings
import com.craftecosystem.speech.SpeechUpdate
import com.craftecosystem.speech.SpokenWord
import com.craftecosystem.speech.spokenText
import com.designprototype.workshop.data.DwAsrModelStatus
import com.designprototype.workshop.data.attempt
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
): DwAsrSpeechModel.Outcome {
    val model = status.model
    val head = model?.headFor(languageTag)
    if (model == null || head == null || !dwAsrModelMayLoad(status)) {
        recorder.stop()
        return DwAsrSpeechModel.Outcome.Refused("the speech model on this phone does not write this language")
    }
    val folder = dwAsrModelDir(context, model.modelId)
    val begun = SystemClock.elapsedRealtime()
    val heard = LiveText()
    return coroutineScope {
        val sound = Channel<FloatArray>(Channel.UNLIMITED)
        val capture = launch(Dispatchers.IO) {
            try {
                recorder.readBlocks(LIVE_LIMIT_MILLIS, LIVE_BLOCK_SAMPLES) { sound.trySend(it) }
            } finally {
                sound.close()
                recorder.stop()
            }
            withContext(Dispatchers.Main) { onStopped() }
        }
        val run = attempt {
            withContext(Dispatchers.Default) {
                SpeechEngine(File(folder, head.graphFileName), File(folder, head.voiceFileName.orEmpty())).use { engine ->
                    engine.live(SpeechSettings(languageTag.substringBefore('-'))).use { live ->
                        for (block in sound) {
                            ensureActive()
                            val text = heard.take(live.push(block))
                            withContext(Dispatchers.Main) { onText(text) }
                        }
                        heard.take(live.finish())
                    }
                }
            }
        }
        recorder.requestStop()
        capture.join()
        val failure = run.exceptionOrNull()
        val text = run.getOrNull() ?: heard.settledText()
        if (failure != null && text.isEmpty()) {
            DwAsrSpeechModel.Outcome.Refused(failure.message ?: failure.javaClass.simpleName)
        } else {
            DwAsrSpeechModel.Outcome.Text(text, SystemClock.elapsedRealtime() - begun)
        }
    }
}
