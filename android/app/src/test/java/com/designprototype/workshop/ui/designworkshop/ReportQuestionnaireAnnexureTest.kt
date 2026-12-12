package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.QFeature
import com.designprototype.workshop.data.CustomAnswerDto
import com.designprototype.workshop.data.CustomEntryDto
import com.designprototype.workshop.data.CustomQuestionDto
import com.designprototype.workshop.data.CustomQuestionnaireDto
import com.designprototype.workshop.data.CustomSectionDto
import com.designprototype.workshop.data.DwQuestionnaireAnswer
import com.designprototype.workshop.data.DwQuestionnaireItem
import com.designprototype.workshop.data.DwQuestionnaireSitting
import com.designprototype.workshop.data.dwQuestionnaireItemOf
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class ReportQuestionnaireAnnexureTest {

    private val answers = listOf(
        DwQuestionnaireAnswer(
            prompt = "How many looms?", answerText = "12",
            notes = "counted with the master weaver",
            sectionCode = "A", sectionTitle = "Household", isRequired = true,
        ),
        DwQuestionnaireAnswer(
            prompt = "Who weaves?", sectionCode = "A", sectionTitle = "Household", isRequired = true,
        ),
        DwQuestionnaireAnswer(
            prompt = "Optional and unanswered", sectionCode = "A", sectionTitle = "Household",
        ),
        DwQuestionnaireAnswer(
            prompt = "Old wording of the dye question", answerText = "Indigo",
            sectionCode = "B", sectionTitle = "Dyeing", isRetired = true,
        ),
        DwQuestionnaireAnswer(
            prompt = "Which dyes?", answerText = "Indigo and madder",
            sectionCode = "B", sectionTitle = "Dyeing",
        ),
    )

    private val sitting = DwQuestionnaireSitting(
        entryId = "cmentry000123456789", title = "First sitting", respondentName = "Padma Meher",
        source = "APP", notes = "Recorded in the courtyard.",
        recordedAt = "2026-03-04T09:30:00+00:00", recordedBy = "A. Mohanty", answers = answers,
    )

    private fun blank(
        prompt: String, code: String, title: String,
        required: Boolean = false, retired: Boolean = false,
    ) = DwQuestionnaireAnswer(
        prompt = prompt, sectionCode = code, sectionTitle = title,
        isRequired = required, isRetired = retired,
    )

    private val emptySitting = DwQuestionnaireSitting(
        entryId = "cmempty00000000000", title = "Never filled in",
        answers = listOf(
            blank("How many looms?", "A", "Household", required = true),
            blank("Who weaves?", "A", "Household", required = true),
            blank("Optional and unanswered", "A", "Household"),
            blank("Old wording of the dye question", "B", "Dyeing", retired = true),
            blank("Which dyes?", "B", "Dyeing"),
        ),
    )

    private val item = DwQuestionnaireItem(
        questionnaireId = "cmq0001", title = "Barpali loom survey", description = "Household level.",
        version = 3, sourceFilename = "barpali.xlsx", questionCount = 4, answersHeld = true,
        sittings = listOf(sitting, emptySitting),
    )

    private fun question(
        id: String, prompt: String, required: Boolean = false, active: Boolean = true,
    ) = CustomQuestionDto(id = id, prompt = prompt, isRequired = required, isActive = active)

    private val wire = CustomQuestionnaireDto(
        id = "cmq0001", title = "Barpali loom survey", description = "Household level.",
        designWorkshopId = "w1", version = 3, sourceFilename = "barpali.xlsx",
        questionCount = 5,
        sections = listOf(
            CustomSectionDto(
                id = "s1", code = "A", title = "Household",
                questions = listOf(
                    question("q1", "How many looms?", required = true),
                    question("q2", "Who weaves?", required = true),
                    question("q3", "Optional and unanswered"),
                ),
            ),
            CustomSectionDto(
                id = "s2", code = "B", title = "Dyeing",
                questions = listOf(
                    question("q4", "Old wording of the dye question", active = false),
                    question("q5", "Which dyes?"),
                ),
            ),
        ),
        entries = listOf(
            CustomEntryDto(
                id = "cmentry000123456789", title = "First sitting", respondentName = "Padma Meher",
                source = "APP", notes = "Recorded in the courtyard.",
                createdAt = "2026-03-04T09:30:00+00:00", createdByName = "A. Mohanty",
                answers = listOf(
                    CustomAnswerDto(questionId = "q1", answerText = "12",
                        notes = "counted with the master weaver"),
                    CustomAnswerDto(questionId = "q4", answerText = "Indigo"),
                    CustomAnswerDto(questionId = "q5", answerText = "Indigo and madder"),
                ),
            ),
            CustomEntryDto(id = "cmempty00000000000", title = "Never filled in"),
        ),
    )

    @Test
    fun `one questionnaire payload becomes the item the annexure prints`() {
        assertEquals(item, dwQuestionnaireItemOf(wire))
    }

    @QFeature("A12")
    @Test
    fun `stated kinds group under their stage, in stage order, and unstated ones keep their shape`() {
        val stages = listOf(
            com.designprototype.workshop.data.StageDto(number = 6, key = "EXISTING_PRODUCTS_BASELINE", title = "Existing Products Baseline"),
            com.designprototype.workshop.data.StageDto(number = 8, key = "MARKET_SURVEY_CAPTURE", title = "Market Survey & Field Data"),
        )
        val survey = item.copy(questionnaireId = "s", title = "Survey", kind = "MARKET_SURVEY")
        val interview = item.copy(questionnaireId = "i", title = "Interview", kind = "WORKSHOP_INTERVIEW")
        val plain = item.copy(questionnaireId = "p", title = "Plain", kind = "")
        val groups = questionnairesByStage(listOf(plain, survey, interview), stages)
        assertEquals(
            listOf(
                "Workshop interview — stage 6, Existing Products Baseline",
                "Market survey — stage 8, Market Survey & Field Data",
                "",
            ),
            groups.map { it.first },
        )
        assertEquals(listOf("Plain"), groups.last().second.map { it.title })
        assertTrue(questionnaireProvenance(survey, stages).contains("filed as Market survey, under stage 8 (Market Survey & Field Data)"))
        val index = questionnaireIndexBlock(listOf(survey))
        assertEquals("Market survey", index.rows.single()[1].joinToString("") { it.text })
    }
}
