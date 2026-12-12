package com.designprototype.workshop.ui

import com.designprototype.workshop.data.PageResponse
import com.designprototype.workshop.data.readEveryPage
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.IOException

class ListReachTest {

    private fun server(total: Int, pageSize: Int, failFrom: Int = Int.MAX_VALUE): suspend (Int) -> PageResponse<String> = { page ->
        if (page >= failFrom) throw IOException("offline")
        val from = (page - 1) * pageSize
        PageResponse(
            items = (from until minOf(from + pageSize, total)).map { "r${it + 1}" },
            total = total,
            page = page,
            pageSize = pageSize,
            pages = (total + pageSize - 1) / pageSize,
        )
    }

    @Test
    fun `revealing then fetching reaches the last of 231 records`() = runBlocking {
        val fetch = server(total = 231, pageSize = 100)
        val first = fetch(1)
        var rows = first.items
        var pages = 1
        var shown = 12
        var presses = 0
        while (true) {
            val reach = ListReach(shown = shown.coerceAtMost(rows.size), loaded = rows.size, serverMore = serverHasMore(pages, 100, first.total))
            if (!reach.more) break
            if (reach.needsFetch()) {
                rows = (rows + fetch(pages + 1).items).distinct()
                pages += 1
            }
            shown = reach.revealed(rows.size)
            presses++
            assertTrue("never loops forever", presses < 100)
        }
        assertEquals(231, rows.size)
        assertEquals(231, shown)
        assertEquals("r231", rows.take(shown).last())
    }

    @Test
    fun `reading every page returns the whole list`() = runBlocking {
        val all = readEveryPage(fetch = server(total = 431, pageSize = 100))
        assertEquals(431, all.items.size)
        assertEquals(431, all.total)
        assertEquals("r431", all.items.last())
    }

    @Test
    fun `a later page that fails keeps what was read and the real total`() = runBlocking {
        val partial = readEveryPage(fetch = server(total = 431, pageSize = 100, failFrom = 3))
        assertEquals(200, partial.items.size)
        assertEquals(431, partial.total)
        assertEquals(
            "Showing 200 of 431. The rest didn't load. Open this again to retry.",
            workshopCapLine(partial.items.size, partial.total, WorkshopListKind.FIELD),
        )
    }
}
