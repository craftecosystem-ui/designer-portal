package com.designprototype.workshop.ui.designworkshop

import android.annotation.SuppressLint
import android.content.Context
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import android.os.SystemClock
import android.util.Log
import androidx.compose.runtime.mutableStateMapOf
import com.designprototype.workshop.data.DwAsrModelFamily
import com.designprototype.workshop.data.DwAsrModelState
import com.designprototype.workshop.data.DwAsrModelStatus
import com.designprototype.workshop.data.attempt
import com.designprototype.workshop.data.dwAsrModelMayLoad
import com.designprototype.workshop.data.dwAsrModelStatusFor
import com.designprototype.workshop.data.dwAsrOfferedModels
import com.k2fsa.sherpa.onnx.FeatureConfig
import com.k2fsa.sherpa.onnx.OfflineModelConfig
import com.k2fsa.sherpa.onnx.OfflineNemoEncDecCtcModelConfig
import com.k2fsa.sherpa.onnx.OfflineOmnilingualAsrCtcModelConfig
import com.k2fsa.sherpa.onnx.OfflineRecognizer
import com.k2fsa.sherpa.onnx.OfflineRecognizerConfig
import kotlinx.coroutines.launch
import java.io.File

internal object DwAsrSpeechModel {

    private const val TAG = "DwAsrSpeechModel"

    private var recognizer: OfflineRecognizer? = null

    const val DW_ASR_MODEL_LOAD_HINT_MS: Long = 8_510L

    private const val DW_ASR_NUM_THREADS = 2

    const val DW_ASR_SAMPLE_RATE = 16_000

    sealed interface Outcome {
        data class Text(val text: String, val decodeMillis: Long) : Outcome

        data class Refused(val detail: String) : Outcome
    }

    fun transcribe(
        context: Context,
        status: DwAsrModelStatus,
        samples: FloatArray,
        languageTag: String,
    ): Outcome = synchronized(this) {
        if (!dwAsrModelMayLoad(status)) {
            return Outcome.Refused(
                "the speech model on this phone has not been checked yet"
            )
        }
        val model = status.model
            ?: return Outcome.Refused("there is no speech model on this phone")
        val head = model.headFor(languageTag)
            ?: return Outcome.Refused(
                "the speech model on this phone does not write this language"
            )
        if (model.family == DwAsrModelFamily.TINYASR) {
            return Outcome.Refused("the engine for this speech model is not in this build")
        }
        val dir = dwAsrModelDir(context, model.modelId)
        val graph = File(dir, head.graphFileName)
        val tokens = File(dir, head.tokensFileName.orEmpty())
        if (!graph.isFile || !tokens.isFile) {
            return Outcome.Refused(
                "the speech model's files are missing from this phone"
            )
        }
        if (samples.isEmpty()) return Outcome.Text("", 0L)

        return attempt {
            val started = SystemClock.elapsedRealtime()
            val engine = recognizer ?: OfflineRecognizer(
                config = OfflineRecognizerConfig(
                    featConfig = FeatureConfig(sampleRate = DW_ASR_SAMPLE_RATE, featureDim = 80),
                    modelConfig = when (model.family) {
                        DwAsrModelFamily.OMNILINGUAL_ASR_CTC -> OfflineModelConfig(
                            omnilingual = OfflineOmnilingualAsrCtcModelConfig(
                                model = graph.absolutePath,
                            ),
                            tokens = tokens.absolutePath,
                            numThreads = DW_ASR_NUM_THREADS,
                            debug = false,
                        )

                        DwAsrModelFamily.NEMO_ENC_DEC_CTC -> OfflineModelConfig(
                            nemo = OfflineNemoEncDecCtcModelConfig(
                                model = graph.absolutePath,
                            ),
                            tokens = tokens.absolutePath,
                            numThreads = DW_ASR_NUM_THREADS,
                            debug = false,
                        )

                        DwAsrModelFamily.TINYASR -> error("TinyASR is not read by this engine")
                    },
                ),
            ).also { recognizer = it }
            val loaded = SystemClock.elapsedRealtime()
            Log.i(TAG, "recogniser ready in ${loaded - started} ms; decoding ${samples.size} samples")

            val stream = engine.createStream()
            val text = try {
                stream.acceptWaveform(samples, DW_ASR_SAMPLE_RATE)
                engine.decode(stream)
                engine.getResult(stream).text
            } finally {
                val _ = attempt { stream.release() }
            }
            val done = SystemClock.elapsedRealtime()
            Log.i(TAG, "decoded in ${done - loaded} ms")
            Outcome.Text(text.trim(), done - loaded)
        }.getOrElse { error ->
            releaseLocked()
            Outcome.Refused(error.message ?: error.javaClass.simpleName)
        }.also {
            releaseLocked()
        }
    }

    fun release() = synchronized(this) { releaseLocked() }

    private fun releaseLocked() {
        val engine = recognizer ?: return
        recognizer = null
        val _ = attempt { engine.release() }
    }
}

internal object DwAsrModelRun {

    private val statuses = mutableStateMapOf<String, DwAsrModelStatus>()

    @Volatile private var warming: Boolean = false

    private val refused = java.util.Collections.synchronizedSet(mutableSetOf<Pair<String, String>>())

    fun installed(): List<DwAsrModelStatus> =
        dwAsrOfferedModels().mapNotNull { statuses[it.modelId] }.filter { dwAsrModelMayLoad(it) }

    fun state(): DwAsrModelState = listOf(
        DwAsrModelState.INSTALLED,
        DwAsrModelState.INSTALLING,
        DwAsrModelState.PAUSED,
    ).firstOrNull { wanted -> statuses.values.any { it.state == wanted } } ?: DwAsrModelState.NOT_INSTALLED

    fun statusFor(tag: String): DwAsrModelStatus? =
        dwAsrModelStatusFor(tag, installed(), synchronized(refused) { refused.toSet() })

    fun publish(status: DwAsrModelStatus) {
        val model = status.model ?: return
        statuses[model.modelId] = status
    }

    fun warm(context: Context, scope: kotlinx.coroutines.CoroutineScope) {
        val unread = dwAsrOfferedModels().filterNot { model ->
            statuses[model.modelId]?.let { dwAsrModelMayLoad(it) } == true
        }
        if (warming || unread.isEmpty()) return
        warming = true
        val app = context.applicationContext
        scope.launch(kotlinx.coroutines.Dispatchers.IO) {
            try {
                unread.forEach { publish(dwAsrReadInstalledModel(app, it)) }
            } finally {
                warming = false
            }
        }
    }

    fun servesLanguage(tag: String): Boolean = dwAsrModelStatusFor(tag, installed()) != null

    fun hasRefused(tag: String): Boolean = servesLanguage(tag) && statusFor(tag) == null

    fun recordRefusal(modelId: String?, tag: String) {
        if (modelId != null) refused += modelId to tag
    }
}

internal class DwAsrPcmRecorder {

    private var record: AudioRecord? = null
    @Volatile private var stopping = false

    val maxMillis: Long = 90_000L

    @SuppressLint("MissingPermission")
    fun start(): String? {
        stop()
        stopping = false
        val minBuffer = AudioRecord.getMinBufferSize(
            DwAsrSpeechModel.DW_ASR_SAMPLE_RATE,
            AudioFormat.CHANNEL_IN_MONO,
            AudioFormat.ENCODING_PCM_16BIT,
        )
        if (minBuffer <= 0) {
            return "Couldn't open the microphone at 16 kHz."
        }
        val built = attempt {
            AudioRecord(
                MediaRecorder.AudioSource.VOICE_RECOGNITION,
                DwAsrSpeechModel.DW_ASR_SAMPLE_RATE,
                AudioFormat.CHANNEL_IN_MONO,
                AudioFormat.ENCODING_PCM_16BIT,
                minBuffer * 4,
            )
        }.getOrNull()
        if (built == null || built.state != AudioRecord.STATE_INITIALIZED) {
            val _ = attempt { built?.release() }
            return "Couldn't start the microphone."
        }
        return attempt {
            built.startRecording()
            record = built
            null
        }.getOrElse {
            val _ = attempt { built.release() }
            "Couldn't start the microphone."
        }
    }

    fun readBlocks(limitMillis: Long, blockSamples: Int, onBlock: (FloatArray) -> Unit) {
        val device = record ?: return
        val chunk = ShortArray(blockSamples)
        var total = 0
        val maxSamples = (limitMillis * DwAsrSpeechModel.DW_ASR_SAMPLE_RATE / 1000L).toInt()
        while (!stopping && total < maxSamples) {
            val read = attempt { device.read(chunk, 0, chunk.size) }.getOrDefault(-1)
            if (read <= 0) break
            val take = minOf(read, maxSamples - total)
            val floats = FloatArray(take)
            for (i in 0 until take) {
                floats[i] = chunk[i] / 32768.0f
            }
            onBlock(floats)
            total += take
        }
    }

    fun readUntilStopped(): FloatArray {
        val out = ArrayList<FloatArray>()
        readBlocks(maxMillis, 4096) { out += it }
        val total = out.sumOf { it.size }
        val samples = FloatArray(total)
        var offset = 0
        out.forEach { part ->
            part.copyInto(samples, offset)
            offset += part.size
        }
        return samples
    }

    fun requestStop() {
        stopping = true
    }

    fun stop() {
        stopping = true
        val device = record ?: return
        record = null
        val _ = attempt { device.stop() }
        val _ = attempt { device.release() }
    }
}
