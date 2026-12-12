package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.jsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class InterviewOwnedAnswersTest {

    private val refusal = """{"detail":{"code":"ANSWER_OWNED_BY_OTHER",""" +
        """"message":"Two answers here were written by Meera.","questionIds":["q2","q3","q2"]}}"""

    @Test
    fun readsTheNamedAnswersFromTheRefusal() {
        val owned = ownedAnswersRefusal(403, refusal)!!
        assertEquals(listOf("q2", "q3"), owned.questionIds)
        assertEquals("Two answers here were written by Meera.", owned.message)
    }

    @Test
    fun sendingWithoutThemKeepsEveryOtherAnswerAndKey() {
        val body = """{"title":"Interview","responses":[{"questionId":"q1","answerText":"a"},""" +
            """{"questionId":"q2","answerText":"b"},{"questionId":"q3","answerText":"c"}]}"""
        val out = Json.parseToJsonElement(withoutAnswers(body, listOf("q2", "q3"))!!) as JsonObject
        assertEquals("Interview", out["title"]!!.jsonPrimitive.content)
        val kept = (out["responses"] as JsonArray).map { ((it as JsonObject)["questionId"] as JsonPrimitive).content }
        assertEquals(listOf("q1"), kept)
    }

    @Test
    fun onlyTypedOrChangedAnswersAreSent() {
        val now = mapOf("q1" to "same", "q2" to " changed ", "q3" to "", "q4" to "new")
        val sent = interviewAnswersToSend(
            listOf("q1", "q2", "q3", "q4"),
            current = { now[it] },
            initial = mapOf("q1" to "same", "q2" to "before", "q3" to "theirs"),
        )
        assertEquals(listOf("q2" to "changed", "q4" to "new"), sent)
    }
}
