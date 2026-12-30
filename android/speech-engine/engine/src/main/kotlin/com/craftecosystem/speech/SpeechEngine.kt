package com.craftecosystem.speech

import java.io.File
import java.util.concurrent.Callable
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.ExecutionException
import java.util.concurrent.Executors

data class SpeechSettings(
    val language: String,
    val beam: Int = 4,
    val saveProcessor: Boolean = true,
    val phrases: List<String> = emptyList(),
    val phraseScore: Float = 0f,
)

class SpeechEngine(model: File, voiceDetector: File, threads: Int = 0) : AutoCloseable {
    private val worker = Executors.newSingleThreadExecutor { Thread(it, "speech-engine") }

    private val openRecognitions: MutableSet<Long> = ConcurrentHashMap.newKeySet()

    private val handle: Long = try {
        onWorker {
            SpeechNative.loadModel(model.path.toByteArray(), voiceDetector.path.toByteArray(), threads)
        }
    } catch (failure: SpeechEngineException) {
        worker.shutdown()
        throw failure
    }

    val languages: List<String> = onWorker {
        String(SpeechNative.languages(handle), Charsets.UTF_8).split('\n').filter { it.isNotEmpty() }
    }

    fun live(settings: SpeechSettings): LiveSpeech = LiveSpeech(this, open(settings, live = true))

    fun recording(settings: SpeechSettings): RecordedSpeech = RecordedSpeech(this, open(settings, live = false))

    private fun open(settings: SpeechSettings, live: Boolean): Long = onWorker {
        SpeechNative.open(
            handle,
            settings.language.toByteArray(),
            live,
            settings.beam,
            settings.saveProcessor,
            settings.phrases.joinToString("\n").toByteArray(),
            settings.phraseScore,
        ).also(openRecognitions::add)
    }

    internal fun closeRecognition(recognition: Long) {
        if (openRecognitions.remove(recognition)) onWorker { SpeechNative.close(recognition) }
    }

    internal fun <T> onWorker(work: () -> T): T {
        if (worker.isShutdown) throw SpeechEngineException("The speech engine is closed.")
        return try {
            worker.submit(Callable { work() }).get()
        } catch (failure: ExecutionException) {
            throw failure.cause ?: failure
        }
    }

    override fun close() {
        if (worker.isShutdown) return
        openRecognitions.toList().forEach(::closeRecognition)
        onWorker { SpeechNative.freeModel(handle) }
        worker.shutdown()
    }
}

class LiveSpeech internal constructor(private val engine: SpeechEngine, private val handle: Long) : AutoCloseable {
    fun push(pcm: FloatArray, count: Int = pcm.size): SpeechUpdate =
        speechUpdate(engine.onWorker { SpeechNative.push(handle, pcm, count) })

    fun finish(): SpeechUpdate = speechUpdate(engine.onWorker { SpeechNative.finish(handle) })

    override fun close() = engine.closeRecognition(handle)
}

class RecordedSpeech internal constructor(private val engine: SpeechEngine, private val handle: Long) : AutoCloseable {
    fun push(pcm: FloatArray, count: Int = pcm.size) {
        engine.onWorker { SpeechNative.push(handle, pcm, count) }
    }

    fun finish() {
        engine.onWorker { SpeechNative.finish(handle) }
    }

    fun next(): SpeechUpdate? = engine.onWorker { SpeechNative.next(handle) }?.let(::speechUpdate)

    override fun close() = engine.closeRecognition(handle)
}
