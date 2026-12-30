package com.craftecosystem.speech

import org.json.JSONObject

class SpeechEngineException(message: String) : Exception(message)

data class SpokenWord(
    val text: String,
    val startSeconds: Double,
    val endSeconds: Double,
    val joinsPrevious: Boolean,
)

data class SpeechUpdate(val settled: List<SpokenWord>, val draft: String?)

fun spokenText(words: List<SpokenWord>): String = buildString {
    words.forEach { word ->
        if (isNotEmpty() && !word.joinsPrevious) append(' ')
        append(word.text)
    }
}

internal fun speechUpdate(json: ByteArray): SpeechUpdate {
    val root = JSONObject(String(json, Charsets.UTF_8))
    val words = root.getJSONArray("words")
    return SpeechUpdate(
        settled = List(words.length()) { index ->
            val word = words.getJSONObject(index)
            SpokenWord(
                text = word.getString("text"),
                startSeconds = word.getDouble("start"),
                endSeconds = word.getDouble("end"),
                joinsPrevious = word.getBoolean("join"),
            )
        },
        draft = if (root.has("draft")) root.getString("draft") else null,
    )
}
