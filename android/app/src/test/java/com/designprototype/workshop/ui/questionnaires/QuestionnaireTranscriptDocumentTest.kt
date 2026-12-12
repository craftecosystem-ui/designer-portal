package com.designprototype.workshop.ui.questionnaires

import org.junit.Assert.assertEquals
import org.junit.Test

class QuestionnaireTranscriptDocumentTest {

    @Test
    fun `the characters a filesystem refuses are replaced, not dropped`() {
        assertEquals(
            "D-RAW-MATERIALS-transcript.md",
            transcriptDocumentFileName("D: RAW/MATERIALS?transcript", "md")
        )
    }

    @Test
    fun `a name that cleans down to nothing still names a file`() {
        assertEquals("transcript.md", transcriptDocumentFileName("///", "md"))
        assertEquals("transcript.md", transcriptDocumentFileName("", "md"))
    }

    @Test
    fun `a two-thousand character prompt does not become a two-thousand character path segment`() {
        val name = transcriptDocumentFileName("क".repeat(400), "md")
        assertEquals(60 + ".md".length, name.length)
    }
}
