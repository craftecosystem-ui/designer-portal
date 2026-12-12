package com.designprototype.workshop.ui.questionnaires

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class QuestionnaireTranscriptsTest {

    @Test
    fun `a section key is the web's key, character for character`() {
        assertEquals("section:abc", questionnaireSectionClipKey("abc"))
        assertTrue(isQuestionnaireSectionClipKey("section:abc"))
    }

    @Test
    fun `an empty box takes the transcript directly`() {
        val outcome = questionnaireTranscriptOutcome("q1", "She dyes the warp first.", "", null)
        assertEquals(
            QuestionnaireTranscriptOutcome.Written("She dyes the warp first."),
            outcome
        )
    }

    @Test
    fun `a second take is APPENDED to the machine's first, not substituted for it`() {
        val outcome = questionnaireTranscriptOutcome(
            key = "q1",
            text = "Then the loom is dressed.",
            inBox = "She dyes the warp first.",
            previousMachine = "She dyes the warp first."
        )
        assertEquals(
            QuestionnaireTranscriptOutcome.Written("She dyes the warp first. Then the loom is dressed."),
            outcome
        )
    }

    @Test
    fun `a box the researcher typed into is OFFERED the transcript, never overwritten`() {
        val outcome = questionnaireTranscriptOutcome(
            key = "q1",
            text = "the machine's version",
            inBox = "what the researcher typed while the artisan spoke",
            previousMachine = null
        )
        assertEquals(QuestionnaireTranscriptOutcome.Offered("the machine's version"), outcome)
    }

    @Test
    fun `a box the researcher CHANGED after dictating is offered, not overwritten`() {
        val outcome = questionnaireTranscriptOutcome(
            key = "q1",
            text = "another take",
            inBox = "the machine said this, and I corrected it",
            previousMachine = "the machine said this"
        )
        assertEquals(QuestionnaireTranscriptOutcome.Offered("another take"), outcome)
    }

    @Test
    fun `accepting an offer appends and cannot lose a syllable`() {
        assertEquals(
            "my own words the offered take",
            questionnaireAcceptOffer("my own words", "the offered take")
        )
    }

    @Test
    fun `a section take is offered nothing and overwrites nothing, even with text on screen`() {
        val outcome = questionnaireTranscriptOutcome(
            key = "section:s1",
            text = "second half of the sitting",
            inBox = "somebody's typing",
            previousMachine = "first half"
        )
        assertEquals(
            QuestionnaireTranscriptOutcome.SectionOnly("first half second half of the sitting"),
            outcome
        )
    }
}
