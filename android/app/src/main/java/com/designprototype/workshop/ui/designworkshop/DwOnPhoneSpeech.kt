package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.speech.SpeechShelf

internal object DwOnPhoneSpeech {
    fun packAnswers(tag: String): Boolean = SpeechShelf.serves(tag) && (!SpeechShelf.hasRefused(tag) || !modelAnswers(tag))

    private fun modelAnswers(tag: String): Boolean =
        DwAsrModelRun.servesLanguage(tag) && !DwAsrModelRun.hasRefused(tag)

    fun serves(tag: String): Boolean = SpeechShelf.serves(tag) || DwAsrModelRun.servesLanguage(tag)

    fun hasRefused(tag: String): Boolean = serves(tag) && !packAnswers(tag) && !modelAnswers(tag)
}
