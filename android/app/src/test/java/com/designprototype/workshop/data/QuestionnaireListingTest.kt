package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.coroutines.Continuation
import kotlin.coroutines.CoroutineContext
import kotlin.coroutines.EmptyCoroutineContext
import kotlin.coroutines.startCoroutine

class QuestionnaireListingTest {

    private fun row(id: String, title: String = id) =
        CustomQuestionnaireSummaryDto(id = id, title = title)

    private fun server(
        total: Int,
        pageSize: Int = DW_LIST_PAGE_SIZE,
    ): (Int, Int) -> PageResponse<CustomQuestionnaireSummaryDto> = { page, _ ->
        val from = (page - 1) * pageSize
        val slice = (from until minOf(from + pageSize, total)).map { row("q-$it") }
        PageResponse(
            items = slice,
            total = total,
            page = page,
            pageSize = pageSize,
            pages = (total + pageSize - 1) / pageSize,
        )
    }

    @Test
    fun `the granted questionnaire that sorts last is in the list`() {
        val listing = drive(server(total = 121))

        assertEquals(121, listing.items.size)
        assertEquals(121, listing.total)
        assertFalse("a fully-read list must not claim to be a prefix", listing.truncated)
        assertNotNull(
            "the last row — where a viewer grant lands in a createdAt-desc ordering — must be present",
            listing.items.firstOrNull { it.id == "q-120" }
        )
    }

    @Test
    fun `the walk is capped and admits the list is a prefix`() {
        var calls = 0
        val beyond = DW_LIST_MAX_PAGES * DW_LIST_PAGE_SIZE + 500
        val listing = drive { page, size -> calls++; server(total = beyond)(page, size) }

        assertEquals(DW_LIST_MAX_PAGES, calls)
        assertEquals(DW_LIST_MAX_PAGES * DW_LIST_PAGE_SIZE, listing.items.size)
        assertEquals(beyond, listing.total)
        assertTrue(listing.truncated)
    }

    @Test
    fun `a connection that dies after page one keeps page one`() {
        val listing = drive { page, size ->
            if (page > 1) throw java.io.IOException("connection reset")
            server(total = 250)(page, size)
        }

        assertEquals(DW_LIST_PAGE_SIZE, listing.items.size)
        assertEquals(250, listing.total)
        assertTrue(listing.truncated)
    }

    private fun drive(
        fetch: (Int, Int) -> PageResponse<CustomQuestionnaireSummaryDto>,
    ): PagedListing<CustomQuestionnaireSummaryDto> {
        var outcome: Result<PagedListing<CustomQuestionnaireSummaryDto>>? = null
        val block: suspend () -> PagedListing<CustomQuestionnaireSummaryDto> = {
            walkPagedListing(idOf = { it.id }) { page, pageSize -> fetch(page, pageSize) }
        }
        block.startCoroutine(
            object : Continuation<PagedListing<CustomQuestionnaireSummaryDto>> {
                override val context: CoroutineContext = EmptyCoroutineContext
                override fun resumeWith(result: Result<PagedListing<CustomQuestionnaireSummaryDto>>) {
                    outcome = result
                }
            }
        )
        return checkNotNull(outcome) { "the walk suspended; every fetch in this test is synchronous" }
            .getOrThrow()
    }
}
