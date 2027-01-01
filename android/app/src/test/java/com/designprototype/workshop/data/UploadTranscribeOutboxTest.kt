package com.designprototype.workshop.data

import com.designprototype.workshop.questionnaire.QFeature
import com.designprototype.workshop.transcript.data.TranscribeChoices
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class UploadTranscribeOutboxTest {
    @After fun forgetChoices() = TranscribeChoices.clear()

    private fun pending(mediaType: String, mimeType: String, processing: List<String>?) = PendingMedia(
        localPath = "/data/user/0/app/files/outbox/abc",
        originalFilename = "clip",
        mimeType = mimeType,
        mediaType = mediaType,
        processing = processing,
    )

    private fun requestFor(pm: PendingMedia) = pendingMediaCompleteRequest(
        pm = pm,
        filename = "workshop-clip-1",
        linkedRecordType = "product",
        linkedRecordId = "cm_product_1",
        objectKey = "media/u1/abc",
        bucket = "field-media",
        publicUrl = null,
        sizeBytes = 2048,
        recordedAt = "2026-11-03T10:00:00Z",
    )

    @QFeature("F6")
    @Test fun `a queued file sends exactly the choice it was queued with`() {
        assertEquals(listOf("TRANSCRIPTION"), requestFor(pending("VIDEO", "video/mp4", listOf("TRANSCRIPTION"))).processingRequests)
        assertEquals(emptyList<String>(), requestFor(pending("AUDIO", "audio/mp4", emptyList())).processingRequests)
    }

    @Test fun `a recording says what it is, whether it is private, and no date of the phone`() {
        val plain = pending("AUDIO", "audio/mp4", listOf("TRANSCRIPTION"))
        val recording = requestFor(plain.copy(recording = true, isPrivate = true))
        assertEquals(true, recording.transcribeRecording)
        assertEquals(true, recording.isPrivate)
        assertNull(recording.recordedAt)
        val other = requestFor(plain)
        assertNull(other.transcribeRecording)
        assertNull(other.isPrivate)
        assertEquals("2026-11-03T10:00:00Z", other.recordedAt)
    }
}
