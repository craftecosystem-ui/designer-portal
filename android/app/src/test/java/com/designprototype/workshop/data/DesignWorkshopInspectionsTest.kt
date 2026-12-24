package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DesignWorkshopInspectionsTest {

    private fun eligible(id: String, name: String = id, role: String = "INSPECTOR") =
        DwEligibleInspectorDto(id = id, name = name, email = "$id@example.org", role = role)

    private fun assigned(id: String, name: String = id, role: String = "INSPECTOR") =
        DwInspectorDto(userId = id, name = name, email = "$id@example.org", role = role)

    private val reader = "u-reader"

    private val json = Json {
        ignoreUnknownKeys = true
        explicitNulls = false
        isLenient = true
        coerceInputValues = true
    }

    @Test
    fun `an inspector the server no longer offers is still offered here, ticked and marked`() {
        val choices = dwInspectorChoices(
            eligible = listOf(eligible("u-active")),
            inspectors = listOf(assigned("u-barred")),
            readerId = reader,
            eligibleListComplete = true,
        )

        assertEquals(listOf("u-active", "u-barred"), choices.map { it.userId })
        assertFalse(choices.first { it.userId == "u-active" }.assignedButIneligible)
        assertTrue(
            "an assigned account missing from a COMPLETE eligible list must be marked, or an admin " +
                "cannot tell it from an ordinary option",
            choices.first { it.userId == "u-barred" }.assignedButIneligible
        )
    }

    @Test
    fun `a tick narrowed out by a search is handed back, so the next save cannot end it`() {
        val choices = dwInspectorChoices(
            eligible = listOf(eligible("u-second")),
            inspectors = emptyList(),
            readerId = reader,
            eligibleListComplete = false,
            retained = listOf(eligible("u-first")),
        )
        assertEquals(listOf("u-second", "u-first"), choices.map { it.userId })
        assertTrue("a retained account says nothing about eligibility", choices.none { it.assignedButIneligible })
    }

    @Test
    fun `the reader's own inspection is kept, and never called barred`() {
        val choices = dwInspectorChoices(
            eligible = listOf(eligible("u-a")),
            inspectors = listOf(assigned(reader, role = "ADMIN"), assigned("u-barred")),
            readerId = reader,
            eligibleListComplete = true,
        )

        assertEquals(listOf("u-a", reader, "u-barred"), choices.map { it.userId })
        assertFalse(
            "the reader is missing from the eligible list for being the reader, which says nothing " +
                "about the access list",
            choices.first { it.userId == reader }.assignedButIneligible
        )
        assertTrue(
            "the rule still marks everybody else it can prove",
            choices.first { it.userId == "u-barred" }.assignedButIneligible
        )
    }

    @Test
    fun `the payload is exactly what is ticked - there is no creator row to re-attach`() {
        val selection = DwInspectorSelection.adopt(listOf(assigned("u-a"), assigned("u-b")))
            .withSelection(setOf("u-b", "u-c"))
        assertEquals(setOf("u-c"), selection.added)
        assertEquals(setOf("u-a"), selection.removed)
        assertTrue(selection.dirty)
        assertEquals(setOf("u-b", "u-c"), selection.payload().toSet())
    }

    @Test
    fun `an inspection payload from a server predating readOnly still decodes, and reads as read-only`() {
        val decoded = json.decodeFromString(
            DwInspectionDetailDto.serializer(),
            """{"id":"w-1","title":"Sambalpuri Ikat","stages":{},"completeness":{}}"""
        )
        assertNull(decoded.readOnly)
        assertTrue(dwInspectionIsReadOnly(decoded.readOnly))
    }
}
