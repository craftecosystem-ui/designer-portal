package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class QuestionnaireInterchangeTest {

    private val json = Json {
        ignoreUnknownKeys = true
        explicitNulls = false
        isLenient = true
        coerceInputValues = true
    }

    private fun decode(raw: String) = json.decodeFromString(QFormChangeReportDto.serializer(), raw)

    private val IMPORTED = """
    {
     "answersImported": 1,
     "answersSkipped": 0,
     "created": 2,
     "entriesCreated": 1,
     "problems": [],
     "provenance": {
      "action": "answersImported",
      "answersImported": 1,
      "entriesCreated": 1,
      "reason": "1 answers were already typed into this workbook, so they were recorded as 1 sitting and attributed to you. This file carries no Question IDs and no Questionnaire ID, which is what says it was filled in by hand rather than downloaded out of the platform — if somebody else recorded these interviews, say so in each sitting's notes, because the app can only attribute them to whoever uploaded the file.",
      "sourceQuestionnaireId": null
     },
     "removed": 0,
     "retired": 0,
     "sections": 1,
     "superseded": 0,
     "unchanged": 0,
     "versionAfter": 1,
     "versionBefore": 1
    }
    """.trimIndent()

    private val SKIPPED = """
    {
     "answersImported": 0,
     "answersSkipped": 1,
     "created": 2,
     "entriesCreated": 0,
     "problems": [
      {
       "reason": "This workbook came out of the platform (its Details sheet names questionnaire cmsvfnb4y0001qq1bzd2g48lq), and the 1 answers in it are fieldwork that is already recorded there, under the names of the people who recorded it. Its questions were imported and its answers were NOT: copying them into a second questionnaire would duplicate that fieldwork and record it under your name. Open the questionnaire they belong to in order to read them, or type your own interviews into a blank pro-forma.",
       "row": null,
       "severity": "warning",
       "sheet": "Questionnaire",
       "value": null
      }
     ],
     "provenance": {
      "action": "answersNotImported",
      "answersSkipped": 1,
      "reason": "This workbook came out of the platform (its Details sheet names questionnaire cmsvfnb4y0001qq1bzd2g48lq), and the 1 answers in it are fieldwork that is already recorded there, under the names of the people who recorded it. Its questions were imported and its answers were NOT: copying them into a second questionnaire would duplicate that fieldwork and record it under your name. Open the questionnaire they belong to in order to read them, or type your own interviews into a blank pro-forma.",
      "sourceQuestionnaireId": "cmsvfnb4y0001qq1bzd2g48lq"
     },
     "removed": 0,
     "retired": 0,
     "sections": 1,
     "superseded": 0,
     "unchanged": 0,
     "versionAfter": 1,
     "versionBefore": 1
    }
    """.trimIndent()

    private val EDITED = """
    {
     "created": 0,
     "details": [],
     "problems": [],
     "removed": 0,
     "retired": 0,
     "sections": 0,
     "superseded": 0,
     "unchanged": 2,
     "updated": 0,
     "versionAfter": 1,
     "versionBefore": 1
    }
    """.trimIndent()

    @Test
    fun `the hand-typed import is read off the keys the server actually sends`() {
        val report = decode(IMPORTED)
        assertEquals(2, report.created)
        assertEquals(1, report.sections)
        assertEquals(1, report.entriesCreated)
        assertEquals(1, report.answersImported)
        assertEquals(0, report.answersSkipped)
        assertNotNull("provenance is the whole point of this reply", report.provenance)
        val provenance = report.provenance!!
        assertEquals(QFORM_ANSWERS_IMPORTED, provenance.action)
        assertNull("a hand-filled file names no source questionnaire", provenance.sourceQuestionnaireId)
        assertTrue(provenance.reason.contains("attributed to you"))
    }

    @Test
    fun `the platform-workbook skip is read, including which questionnaire it came out of`() {
        val report = decode(SKIPPED)
        assertEquals("the QUESTIONS still arrive — the uploader is not punished", 2, report.created)
        assertEquals(0, report.entriesCreated)
        assertEquals(0, report.answersImported)
        assertEquals(1, report.answersSkipped)
        val provenance = report.provenance!!
        assertEquals(QFORM_ANSWERS_NOT_IMPORTED, provenance.action)
        assertEquals("cmsvfnb4y0001qq1bzd2g48lq", provenance.sourceQuestionnaireId)
        assertTrue(provenance.reason.contains("already recorded"))
        assertEquals(1, report.problems.size)
        assertEquals("Questionnaire", report.problems[0].sheet)
        assertNull("a whole-file problem has no row", report.problems[0].row)
    }

    @Test
    fun `the edit path's report decodes even though it omits every answer-related key`() {
        val report = decode(EDITED)
        assertEquals(2, report.unchanged)
        assertEquals(0, report.updated)
        assertTrue("`details` is present and empty on an edit that changed nothing", report.details.isEmpty())
        assertNull("the edit path sends no provenance at all", report.provenance)
        assertEquals("absent must read as zero, not crash", 0, report.entriesCreated)
        assertEquals(0, report.answersImported)
        assertEquals(0, report.answersSkipped)
    }

    @Test
    fun `a whole-file problem that is not the provenance sentence survives the filter`() {
        val report = decode(SKIPPED).let { skipped ->
            skipped.copy(
                problems = skipped.problems + QFormProblemDto(
                    sheet = "Questionnaire",
                    row = null,
                    severity = "error",
                    reason = "The Questions sheet could not be found, so the first sheet was read instead.",
                )
            )
        }
        val shown = qFormProblemsToShow(report)
        assertEquals(1, shown.size)
        assertTrue(shown[0].reason.contains("could not be found"))
    }

    @Test
    fun `a traversal in the header cannot escape the downloads folder`() {
        assertEquals(
            "passwd",
            filenameFromContentDisposition("""attachment; filename="../../etc/passwd"""")
        )
        assertEquals("survey.xlsx", safeDownloadName("""C:\Windows\survey.xlsx"""))
        assertNull("a name that cleans away to nothing must fall back", safeDownloadName("../"))
        assertNull(safeDownloadName("   "))
    }
}
