package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.time.Duration
import java.time.Instant
import java.time.OffsetDateTime
import java.time.ZoneOffset

class DwInterruptedCreateTest {

    private fun row(
        id: String,
        title: String,
        createdById: String?,
        createdAt: String? = null,
    ) = DesignWorkshopDto(id = id, title = title, createdById = createdById, createdAt = createdAt)

    private fun serverStamp(instant: Instant): String =
        OffsetDateTime.ofInstant(instant, ZoneOffset.UTC).toString()

    private val stamp: Instant = Instant.parse("2026-08-22T06:00:00Z")

    @Test
    fun `exactly one workshop this account made under this title is the interrupted create`() {
        val answer = dwResumedCreateFrom(
            title = "Sambalpuri ikat, Bargarh",
            sessionUserId = "admin-1",
            rows = listOf(row("dw-9", "Sambalpuri ikat, Bargarh", "admin-1")),
            claimedRemoteIds = emptySet(),
        )
        assertEquals(DwResumedCreate.Found("dw-9"), answer)
    }

    @Test
    fun `two candidates are refused rather than guessed between`() {
        val answer = dwResumedCreateFrom(
            title = "Untitled design workshop",
            sessionUserId = "admin-1",
            rows = listOf(
                row("dw-1", "Untitled design workshop", "admin-1"),
                row("dw-2", "Untitled design workshop", "admin-1"),
            ),
            claimedRemoteIds = emptySet(),
        )
        assertTrue(answer is DwResumedCreate.Ambiguous)
    }

    @Test
    fun `a workshop another account created is never adopted`() {
        val answer = dwResumedCreateFrom(
            title = "Sambalpuri ikat, Bargarh",
            sessionUserId = "admin-1",
            rows = listOf(row("dw-9", "Sambalpuri ikat, Bargarh", "admin-2")),
            claimedRemoteIds = emptySet(),
        )
        assertEquals(DwResumedCreate.None, answer)
    }

    @Test
    fun `a workshop another draft on this phone already points at is not a candidate`() {
        val answer = dwResumedCreateFrom(
            title = "Sambalpuri ikat, Bargarh",
            sessionUserId = "admin-1",
            rows = listOf(row("dw-9", "Sambalpuri ikat, Bargarh", "admin-1")),
            claimedRemoteIds = setOf("dw-9"),
        )
        assertEquals(DwResumedCreate.None, answer)
    }

    @Test
    fun `a title that merely contains the search term is not this draft's workshop`() {
        val answer = dwResumedCreateFrom(
            title = "Ikat",
            sessionUserId = "admin-1",
            rows = listOf(row("dw-9", "Ikat, Bargarh — phase two", "admin-1")),
            claimedRemoteIds = emptySet(),
        )
        assertEquals(DwResumedCreate.None, answer)
    }

    @Test
    fun `last month's workshop of the same name is not this week's interrupted create`() {
        val answer = dwResumedCreateFrom(
            title = "Sambalpuri ikat, Bargarh",
            sessionUserId = "admin-1",
            rows = listOf(
                row("dw-july", "Sambalpuri ikat, Bargarh", "admin-1", serverStamp(stamp.minus(Duration.ofDays(35))))
            ),
            claimedRemoteIds = emptySet(),
            createSentAt = stamp.toString(),
        )
        assertEquals(DwResumedCreate.None, answer)
    }

    @Test
    fun `a clock days out of step still finds the create`() {
        val answer = dwResumedCreateFrom(
            title = "Sambalpuri ikat, Bargarh",
            sessionUserId = "admin-1",
            rows = listOf(
                row("dw-9", "Sambalpuri ikat, Bargarh", "admin-1", serverStamp(stamp.minus(Duration.ofDays(6))))
            ),
            claimedRemoteIds = emptySet(),
            createSentAt = stamp.toString(),
        )
        assertEquals(DwResumedCreate.Found("dw-9"), answer)
    }

    @Test
    fun `the row the stage screen minted for this very create does not claim it`() {
        val claims = listOf(
            DwDraftClaim(
                remoteId = null,
                title = "Sambalpuri ikat, Bargarh",
                idComesFromTheKeyAlone = false,
                awaitingCreate = true,
            ),
            DwDraftClaim(
                remoteId = "dw-9",
                title = "Sambalpuri ikat, Bargarh",
                idComesFromTheKeyAlone = true,
                awaitingCreate = false,
            ),
        )
        assertEquals(emptySet<String>(), dwClaimedRemoteIds(claims))
    }

    @Test
    fun `a create that is already on the server is not declined, whoever is signed in`() {
        assertTrue(createMustBeDeclined(alreadyOnServer = false, sessionMayCreate = false))
        assertTrue(!createMustBeDeclined(alreadyOnServer = true, sessionMayCreate = false))
    }
}
