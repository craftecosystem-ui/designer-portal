package com.designprototype.workshop.transcript

import com.designprototype.workshop.transcript.TranscriptContractTest.Companion.json
import com.designprototype.workshop.transcript.data.AudioIsolationEnvelope
import com.designprototype.workshop.transcript.data.EnglishNotice
import com.designprototype.workshop.transcript.data.Transcript
import com.designprototype.workshop.transcript.data.TranscriptStrings
import com.designprototype.workshop.transcript.data.TranscriptionSwitchBody
import com.designprototype.workshop.transcript.data.TranslationStatus
import com.designprototype.workshop.transcript.data.switches
import kotlinx.serialization.json.jsonObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class TranscribeOnlyTest {
    @Test fun `the switches carry the transcribe only choice both ways`() {
        val on = json.decodeFromString(AudioIsolationEnvelope.serializer(), """{"transcribeOnly":true}""")
        assertEquals(true, on.switches().transcribeOnly)
        val off = json.decodeFromString(AudioIsolationEnvelope.serializer(), """{"transcribeOnly":false}""")
        assertEquals(false, off.switches().transcribeOnly)
        assertNull("an older server says nothing, so no choice is drawn", AudioIsolationEnvelope().switches().transcribeOnly)
        val body = json.parseToJsonElement(
            json.encodeToString(TranscriptionSwitchBody.serializer(), TranscriptionSwitchBody(transcribeOnly = true))
        ).jsonObject
        assertEquals("true", body["transcribeOnly"].toString())
        assertFalse("autoTranscribeVideo" in body)
    }
}
