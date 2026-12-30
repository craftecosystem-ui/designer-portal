package com.craftecosystem.speech

internal object SpeechNative {
    init {
        System.loadLibrary("craft_speech")
    }

    @JvmStatic
    external fun loadModel(modelPath: ByteArray, vadPath: ByteArray, threads: Int): Long

    @JvmStatic
    external fun languages(model: Long): ByteArray

    @JvmStatic
    external fun freeModel(model: Long)

    @JvmStatic
    external fun open(
        model: Long,
        language: ByteArray,
        live: Boolean,
        beam: Int,
        lowCpu: Boolean,
        phrases: ByteArray,
        phraseScore: Float,
    ): Long

    @JvmStatic
    external fun push(recognition: Long, pcm: FloatArray, count: Int): ByteArray

    @JvmStatic
    external fun finish(recognition: Long): ByteArray

    @JvmStatic
    external fun next(recognition: Long): ByteArray?

    @JvmStatic
    external fun close(recognition: Long)
}
