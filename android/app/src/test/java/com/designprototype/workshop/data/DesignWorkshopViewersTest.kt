package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DesignWorkshopViewersTest {

    private val creator = "u-creator"

    private val reader = "u-reader"

    private fun eligible(id: String, name: String = id, role: String = "DESIGNER") =
        DwEligibleViewerDto(id = id, name = name, email = "$id@example.org", role = role)

    private fun granted(id: String, name: String = id, role: String = "DESIGNER") =
        DwViewerDto(userId = id, name = name, email = "$id@example.org", role = role)

    @Test
    fun `a viewer the server no longer offers is still offered here, ticked and marked`() {
        val choices = dwViewerChoices(
            eligible = listOf(eligible("u-active")),
            viewers = listOf(granted("u-suspended")),
            creatorId = creator,
            readerId = reader,
            eligibleListComplete = true,
        )

        assertEquals(listOf("u-active", "u-suspended"), choices.map { it.userId })
        assertFalse(choices.first { it.userId == "u-active" }.grantedButIneligible)
        assertTrue(
            "a granted account missing from the eligible list must be marked, or an admin cannot " +
                "tell it from an ordinary option",
            choices.first { it.userId == "u-suspended" }.grantedButIneligible
        )
    }

    @Test
    fun `the admin reading is never offered to themselves, but a row they hold is kept unmarked`() {
        val choices = dwViewerChoices(
            eligible = listOf(eligible(reader, role = "ADMIN"), eligible("u-a")),
            viewers = listOf(granted(reader, role = "ADMIN"), granted("u-suspended")),
            creatorId = creator,
            readerId = reader,
            eligibleListComplete = true,
            retained = listOf(eligible(reader, role = "ADMIN")),
        )

        assertEquals(listOf("u-a", reader, "u-suspended"), choices.map { it.userId })
        assertFalse(
            "the reader's own row is no evidence about the designer roster",
            choices.first { it.userId == reader }.grantedButIneligible
        )
        assertTrue(
            "the mark still says what it can prove about everybody else",
            choices.first { it.userId == "u-suspended" }.grantedButIneligible
        )

        val unheld = dwViewerChoices(
            eligible = listOf(eligible(reader, role = "ADMIN"), eligible("u-a")),
            viewers = emptyList(),
            creatorId = creator,
            readerId = reader,
            eligibleListComplete = true,
        )
        assertEquals(listOf("u-a"), unheld.map { it.userId })
    }

    @Test
    fun `a colleague ticked under one search is still there after the next one`() {
        val answer = listOf(eligible("u-second", name = "Second Surname"))
        val ticked = eligible("u-first", name = "Unrelated Designer Nabakalebara8a886916")

        val choices = dwViewerChoices(
            eligible = answer,
            viewers = emptyList(),
            creatorId = creator,
            readerId = reader,
            eligibleListComplete = false,
            retained = listOf(ticked),
        )

        assertEquals(listOf("u-second", "u-first"), choices.map { it.userId })
        assertFalse(
            "a colleague narrowed out by a search term has not been suspended from the roster",
            choices.first { it.userId == "u-first" }.grantedButIneligible
        )
    }

    @Test
    fun `a creator row the server reported is re-attached to the payload`() {
        val selection = DwViewerSelection
            .adopt(rows = listOf(granted(creator), granted("u-a")), creatorId = creator)
            .withSelection(setOf("u-a", "u-b"))

        assertEquals(setOf("u-a", "u-b", creator), selection.payload().toSet())
    }

    @Test
    fun `unticking somebody is what removes them, and it is counted before it is sent`() {
        val selection = DwViewerSelection
            .adopt(rows = listOf(granted("u-a"), granted("u-b")), creatorId = creator)
            .withSelection(setOf("u-b", "u-c"))

        assertTrue(selection.dirty)
        assertEquals(setOf("u-c"), selection.added)
        assertEquals(setOf("u-a"), selection.removed)
        assertEquals(2, selection.resultingCount)
        assertEquals(setOf("u-b", "u-c"), selection.payload().toSet())
    }

    @Test
    fun `adding one colleague does not revoke the suspended one`() {
        val viewers = listOf(granted("u-suspended"))
        val choices = dwViewerChoices(listOf(eligible("u-new")), viewers, creator, reader, true)
        var selection = DwViewerSelection.adopt(viewers, creator)

        selection = selection.withSelection(selection.selected + "u-new")

        assertEquals(setOf("u-suspended", "u-new"), selection.payload().toSet())
        assertTrue(selection.removed.isEmpty())
        assertTrue(choices.any { it.userId == "u-suspended" })
    }
}
