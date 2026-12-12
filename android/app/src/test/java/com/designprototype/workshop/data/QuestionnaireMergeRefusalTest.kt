package com.designprototype.workshop.data

import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import retrofit2.HttpException
import retrofit2.Response

class QuestionnaireMergeRefusalTest {

    private fun http(code: Int, body: String): HttpException = HttpException(
        Response.error<Any>(code, body.toResponseBody("application/json".toMediaTypeOrNull()))
    )

    private val duplicateSet =
        """{"detail":{"code":"duplicate_artisan_set","message":"Another interview already covers """ +
            """exactly this set of artisans.","existingInterviewId":"iv-d-black-pottery",""" +
            """"existingInterviewTitle":"D Black Pottery"}}"""

    private val answerConflict =
        """{"detail":{"code":"merge_answer_conflict","message":"Nothing was moved. 2 question(s) are """ +
            """answered differently in “F Wheel and kiln” and “D Black Pottery”: F3 — How long have """ +
            """you worked at this?; D1 — Who taught you. Open each one, keep the wording that is """ +
            """right, then merge.","conflicts":[{"questionId":"q-f3","sectionCode":"F","prompt":""" +
            """"How long have you worked at this?","fields":["answerText"]},{"questionId":"q-d1",""" +
            """"sectionCode":"D","prompt":"Who taught you","fields":["notes"]}]}}"""

    @Test
    fun `every conflicting question survives the decode`() {
        val refusal = questionnaireSaveRefusal(answerConflict, fallback = "The merge could not be completed.")
        assertTrue(refusal.isAnswerConflict)
        assertFalse(refusal.isDuplicateSet)
        assertEquals(listOf("q-f3", "q-d1"), refusal.conflicts.map { it.questionId })
        assertEquals(listOf("F", "D"), refusal.conflicts.map { it.sectionCode })
        assertEquals(
            listOf("F — How long have you worked at this?", "D — Who taught you"),
            refusal.conflicts.map { it.label },
        )
    }

    @Test
    fun `the 409 is read straight off an HttpException`() {
        val refusal = http(409, duplicateSet).questionnaireSaveRefusal("Unable to save questionnaire")
        assertTrue(refusal.isDuplicateSet)
        assertEquals("iv-d-black-pottery", refusal.holderId)
        assertEquals("D Black Pottery", refusal.holderTitle)
    }
}
