package com.designprototype.workshop.ui.questionnaires

import com.designprototype.workshop.data.InterviewResponseDto
import com.designprototype.workshop.data.MediaFileDto
import com.designprototype.workshop.data.QuestionnaireQuestionDto
import com.designprototype.workshop.data.QuestionnaireSectionDto
import org.junit.Assert.assertEquals
import org.junit.Test

class QuestionnaireEditRevealTest {

    private fun question(id: String, sectionCode: String, order: Int, active: Boolean = true) =
        QuestionnaireQuestionDto(
            id = id,
            sectionId = "sec-$sectionCode",
            sectionCode = sectionCode,
            sectionTitle = "Section $sectionCode",
            prompt = "Prompt $order",
            sortOrder = order,
            isActive = active,
        )

    private fun section(code: String, vararg questions: QuestionnaireQuestionDto) =
        QuestionnaireSectionDto(
            id = "sec-$code",
            code = code,
            title = "Section $code",
            sortOrder = code.first().code,
            questions = questions.toList(),
        )

    private fun clip(caption: String) = MediaFileDto(
        id = "media-${caption.hashCode()}",
        originalFilename = "clip.m4a",
        mediaType = "AUDIO",
        caption = caption,
    )

    private val sectionD = section("D", question("d1", "D", 1), question("d2", "D", 2))
    private val sectionF = section("F", question("f1", "F", 1))
    private val sectionK = section("K", question("k1", "K", 1))
    private val instrument = listOf(sectionD, sectionF, sectionK)

    @Test
    fun `sections nobody touched stay closed`() {
        val revealed = questionnaireSectionsToReveal(
            sections = instrument,
            responses = listOf(InterviewResponseDto(questionId = "d1", answerText = "Forty years.")),
            savedMedia = listOf(clip("Section audio: K Section K")),
        )
        assertEquals(setOf("sec-D", "sec-K"), revealed)
    }

    @Test
    fun `hidden boxes still show an answer that was recorded`() {
        assertEquals(
            QuestionnaireAnswerDisplay.RECORDED,
            questionnaireAnswerDisplay(hideAnswers = true, current = "She learnt it from her mother."),
        )
    }
}
