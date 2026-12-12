package com.designprototype.workshop.ui.questionnaires

import com.designprototype.workshop.data.CustomQuestionnaireSummaryDto
import com.designprototype.workshop.data.DeletedCustomEntryDto
import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Test

class QuestionnaireTrashTest {

    private val json = Json { ignoreUnknownKeys = true }

    @Test
    fun `the trash rows decode from the server's shapes`() {
        val row = json.decodeFromString(
            CustomQuestionnaireSummaryDto.serializer(),
            """{"id":"q1","title":"Loom survey","deletedAt":"2026-10-21T09:00:00Z","deletedByName":"Meera"}""",
        )
        assertEquals("Meera", row.deletedByName)
        val sitting = json.decodeFromString(
            DeletedCustomEntryDto.serializer(),
            """{"id":"e1","title":"","respondentName":"Padma","deletedAt":"2026-10-21T09:00:00Z"}""",
        )
        assertEquals("Padma", sitting.respondentName)
    }
}
