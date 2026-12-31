package com.designprototype.workshop.speech

import android.content.Context

object SpeechChoice {
    private const val LAST_TAG = "last_tag"

    private fun preferences(context: Context) =
        context.applicationContext.getSharedPreferences("dictation_language", Context.MODE_PRIVATE)

    fun last(context: Context, among: List<String>): String =
        preferences(context).getString(LAST_TAG, null)?.takeIf { it in among } ?: among.first()

    fun choose(context: Context, tag: String) = preferences(context).edit().putString(LAST_TAG, tag).apply()
}
