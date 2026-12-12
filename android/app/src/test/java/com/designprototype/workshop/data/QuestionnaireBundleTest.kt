package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.ByteArrayOutputStream
import java.util.zip.GZIPOutputStream

class QuestionnaireBundleTest {

    private fun question(
        id: String,
        prompt: String,
        order: Int,
        active: Boolean = true,
        superseded: String? = null,
        required: Boolean = false,
        help: String? = null,
    ) = CustomQuestionDto(
        id = id,
        prompt = prompt,
        helpText = help,
        isRequired = required,
        sortOrder = order,
        isActive = active,
        supersededById = superseded,
    )

    private fun form(
        sections: List<CustomSectionDto>,
        title: String = "Cluster survey",
        version: Int = 7,
    ) = CustomQuestionnaireDto(
        id = "cq_server_side_id",
        title = title,
        description = "  For the fortnight in Nirona  ",
        ownerId = "usr_priya",
        designWorkshopId = "dw_1",
        version = version,
        sections = sections,
        entries = listOf(
            CustomEntryDto(
                id = "entry_1",
                title = "Sitting with Rekha Devi",
                respondentName = "Rekha Devi",
                createdById = "usr_priya",
                createdByName = "Priya",
                answers = listOf(
                    CustomAnswerDto(
                        id = "ans_1",
                        questionId = "q1",
                        answerText = "Her loom was her mother's",
                        answeredById = "usr_priya",
                    )
                ),
            )
        ),
    )

    private val twoSections = listOf(
        CustomSectionDto(
            id = "sec_b", code = "B", title = "Tools", sortOrder = 2,
            questions = listOf(
                question("q3", "  Which tools does the workshop own?  ", order = 1, required = true),
                question("q4", "Retired wording", order = 2, active = false),
                question("q5", "Reworded away", order = 3, superseded = "q6"),
                question("q6", "", order = 4),
            ),
        ),
        CustomSectionDto(
            id = "sec_a", code = "A", title = "The household", sortOrder = 1,
            questions = listOf(question("q1", "Who lives here?", order = 1, help = "  Names only  ")),
        ),
        CustomSectionDto(
            id = "sec_dead", code = "Z", title = "A retired section", sortOrder = 3,
            isActive = false,
            questions = listOf(question("q9", "Should not travel", order = 1)),
        ),
    )

    @Test
    fun `a bundle carries the live questions, in order, and nothing else`() {
        val bundle = questionnaireBundleOf(form(twoSections))
        assertEquals(listOf("A", "B"), bundle.sections.map { it.code })
        assertEquals(2, bundle.questionCount)
        assertEquals("Who lives here?", bundle.sections[0].questions.single().prompt)
        assertEquals("Names only", bundle.sections[0].questions.single().helpText)
        val prompts = bundle.sections.flatMap { it.questions }.map { it.prompt }
        assertFalse(prompts.contains("Retired wording"))
        assertFalse(prompts.contains("Reworded away"))
        assertFalse(prompts.contains("Should not travel"))
        assertTrue(prompts.none { it.isBlank() })
        assertEquals("Which tools does the workshop own?", bundle.sections[1].questions.single().prompt)
        assertEquals("For the fortnight in Nirona", bundle.description)
        assertEquals(7, bundle.sourceVersion)
    }

    @Test
    fun `no answer, no respondent, no owner, no id and no status is IN the format`() {
        val json = canonicalQuestionnaireBundleJson(questionnaireBundleOf(form(twoSections)))
        listOf(
            "Rekha Devi",
            "Her loom was her mother's",
            "usr_priya",
            "cq_server_side_id",
            "entry_1", "ans_1",
            "dw_1",
        ).forEach { forbidden ->
            assertFalse(
                "the peer format leaked `$forbidden`",
                json.contains(forbidden),
            )
        }
        listOf("\"id\"", "\"ownerId\"", "\"createdById\"", "\"status\"", "\"answers\"", "\"entries\"",
            "\"respondentName\"", "\"designWorkshopId\"", "\"recordedBy\"")
            .forEach { key -> assertFalse("the format has a field for $key", json.contains(key)) }
    }

    @Test
    fun `a bundle round-trips through the bytes that cross the wire`() {
        val bundle = questionnaireBundleOf(form(twoSections))
        val read = readQuestionnaireBundle(encodeQuestionnaireBundle(bundle))
        assertTrue("$read", read is QuestionnaireBundleRead.Ok)
        assertEquals(bundle, (read as QuestionnaireBundleRead.Ok).bundle)
    }

    private fun gzipOf(text: String): ByteArray {
        val out = ByteArrayOutputStream()
        GZIPOutputStream(out).use { it.write(text.toByteArray(Charsets.UTF_8)) }
        return out.toByteArray()
    }

    private fun refusalFor(bytes: ByteArray?): QuestionnaireBundleRefusal {
        val read = readQuestionnaireBundle(bytes)
        assertTrue("expected a refusal, got $read", read is QuestionnaireBundleRead.Refused)
        return (read as QuestionnaireBundleRead.Refused).reason
    }

    @Test
    fun `a truncated file is refused whole, and the message says why it looks like this`() {
        val whole = encodeQuestionnaireBundle(questionnaireBundleOf(form(twoSections)))
        val half = whole.copyOfRange(0, whole.size / 2)
        val read = readQuestionnaireBundle(half)
        assertTrue("$read", read is QuestionnaireBundleRead.Refused)
        read as QuestionnaireBundleRead.Refused
        assertEquals(QuestionnaireBundleRefusal.DAMAGED, read.reason)
        assertTrue(read.message, read.message.contains("cannot resume a transfer"))
    }

    @Test
    fun `a file from a newer build is refused rather than half-read`() {
        val newer = gzipOf(
            """{"format":"$QUESTIONNAIRE_BUNDLE_FORMAT","schemaVersion":""" +
                "${QUESTIONNAIRE_BUNDLE_SCHEMA_VERSION + 1}," +
                """"title":"T","sections":[{"code":"A","title":"A","questions":[{"prompt":"p"}]}]}"""
        )
        val read = readQuestionnaireBundle(newer)
        read as QuestionnaireBundleRead.Refused
        assertEquals(QuestionnaireBundleRefusal.NEWER_VERSION, read.reason)
        assertTrue(read.message, read.message.contains("Update the app"))
    }

    @Test
    fun `a decompression bomb is stopped while it inflates`() {
        val bomb = gzipOf("A".repeat(QUESTIONNAIRE_BUNDLE_MAX_INFLATED + 1024))
        assertTrue("a bomb should compress small", bomb.size < 100_000)
        assertEquals(QuestionnaireBundleRefusal.TOO_LARGE, refusalFor(bomb))
    }

    @Test
    fun `the filename is derived, never taken`() {
        assertEquals(
            "Cluster-survey-questions-v7.dpwq",
            questionnaireBundleFilename("Cluster survey", 7),
        )
        assertFalse(questionnaireBundleFilename("../../etc/passwd", 1).contains(".."))
        assertFalse(questionnaireBundleFilename("a/b\\c", 1).contains("/"))
        assertEquals("questionnaire-questions-v1.dpwq", questionnaireBundleFilename("   ", 1))
        assertTrue(questionnaireBundleFilename("कारीगर सर्वेक्षण", 2).startsWith("कारीगर-सर्वेक्षण"))
        assertTrue(questionnaireBundleFilename("x".repeat(200), 1).length < 120)
    }

    @Test
    fun `the code answers exactly one question, about the file in the recipient's hand`() {
        val sent = questionnaireBundleOf(form(twoSections))
        val code = questionnaireHandoffCode(sent)
        val digest = (readQuestionnaireHandoffCode(code) as QuestionnaireHandoffRead.Ok).digest

        val received = (readQuestionnaireBundle(encodeQuestionnaireBundle(sent)) as QuestionnaireBundleRead.Ok).bundle
        val receivedDigest = questionnaireHandoffCode(received).split(":")[2]
        assertEquals(digest, receivedDigest)
        assertTrue(
            questionnaireHandoffVerdict(digest, receivedDigest).contains("the same questionnaire, whole")
        )

        val short = sent.copy(sections = sent.sections.drop(1))
        val shortDigest = questionnaireHandoffCode(short).split(":")[2]
        assertNotEquals(digest, shortDigest)
        val verdict = questionnaireHandoffVerdict(digest, shortDigest)
        assertTrue(verdict, verdict.contains("NOT the file that code was made for"))
        assertTrue("both causes are named, because the remedy differs", verdict.contains("changed after"))
    }
}
