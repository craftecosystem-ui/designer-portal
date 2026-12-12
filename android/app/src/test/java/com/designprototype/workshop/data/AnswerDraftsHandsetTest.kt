package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Test

class AnswerDraftsHandsetTest {
    private val json = Json { ignoreUnknownKeys = true }

    @Test
    fun acceptingSendsTheEditOrTheDraftAsWritten() {
        val pending = listOf(AnswerDraftDto("d1", "q1", "s1", "As drafted"), AnswerDraftDto("d2", "q2", "s1", "Second"))
        val answers = AnswerDrafts.answersToAccept(pending, mapOf("q2" to "Edited"))
        assertEquals(listOf("As drafted", "Edited"), answers.map { it.answerText })
    }

    @Test
    fun theWireShapesDecodeAndAReaderWhoMayNotDraftSeesNothing() {
        val list = json.decodeFromString(
            AnswerDraftListDto.serializer(),
            """{"items":[{"id":"d1","questionId":"q1","sectionId":"s1","draftText":"x","status":"PENDING"}],"transcripts":[{"id":"m1","name":"a.webm"}],"mayDraft":true}""",
        )
        assertEquals("q1", list.items.single().questionId)
        assertFalse(json.decodeFromString(AnswerDraftListDto.serializer(), """{"mayDraft":false}""").mayDraft)
        val response = json.decodeFromString(InterviewResponseDto.serializer(), """{"questionId":"q1","answerOrigin":"MACHINE_SUGGESTED"}""")
        assertEquals("MACHINE_SUGGESTED", response.answerOrigin)
        assertNull(json.decodeFromString(InterviewResponseDto.serializer(), """{"questionId":"q1"}""").answerOrigin)
    }
}
