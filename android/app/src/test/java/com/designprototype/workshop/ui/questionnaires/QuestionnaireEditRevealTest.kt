package com.designprototype.workshop.ui.questionnaires

import org.junit.Assert.assertEquals
import org.junit.Test

class QuestionnaireEditRevealTest {

    @Test
    fun `hidden boxes still show an answer that was recorded`() {
        assertEquals(
            QuestionnaireAnswerDisplay.RECORDED,
            questionnaireAnswerDisplay(hideAnswers = true, current = "She learnt it from her mother."),
        )
    }
}
