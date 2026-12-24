package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.coroutines.Continuation
import kotlin.coroutines.CoroutineContext
import kotlin.coroutines.EmptyCoroutineContext
import kotlin.coroutines.startCoroutine

class DesignWorkshopListingTest {

    private fun row(id: String, title: String = id) = DesignWorkshopDto(id = id, title = title)

    private fun server(total: Int, pageSize: Int = DW_LIST_PAGE_SIZE): (Int, Int) -> DesignWorkshopPageDto =
        { page, _ ->
            val from = (page - 1) * pageSize
            val slice = (from until minOf(from + pageSize, total)).map { row("w-$it") }
            DesignWorkshopPageDto(
                items = slice,
                total = total,
                page = page,
                pageSize = pageSize,
                pages = (total + pageSize - 1) / pageSize,
            )
        }

    @Test
    fun `the granted workshop on page two is in the list`() {
        val listing = drive(server(total = 120))

        assertEquals(120, listing.items.size)
        assertEquals(120, listing.total)
        assertFalse("a fully-read list must not claim to be a prefix", listing.truncated)
        assertTrue(
            "the 119th row — where a viewer grant lands in a createdAt-desc ordering — must be present",
            listing.items.any { it.id == "w-118" }
        )
    }

    @Test
    fun `a failure on the very first page is not swallowed`() {
        var thrown: Throwable? = null
        try {
            drive { _, _ -> throw java.io.IOException("no route to host") }
        } catch (error: Throwable) {
            thrown = error
        }
        assertTrue("page 1 must propagate so the screen can say it is offline", thrown is java.io.IOException)
    }

    private fun drive(fetch: (Int, Int) -> DesignWorkshopPageDto): DesignWorkshopListing {
        var outcome: Result<DesignWorkshopListing>? = null
        val block: suspend () -> DesignWorkshopListing = {
            walkDesignWorkshopPages { page, pageSize -> fetch(page, pageSize) }
        }
        block.startCoroutine(
            object : Continuation<DesignWorkshopListing> {
                override val context: CoroutineContext = EmptyCoroutineContext
                override fun resumeWith(result: Result<DesignWorkshopListing>) {
                    outcome = result
                }
            }
        )
        return checkNotNull(outcome) { "the walk suspended; every fetch in this test is synchronous" }
            .getOrThrow()
    }
}
