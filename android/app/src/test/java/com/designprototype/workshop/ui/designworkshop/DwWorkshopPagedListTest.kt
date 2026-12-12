package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.data.DesignWorkshopDto
import com.designprototype.workshop.data.DesignWorkshopPageDto
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DwWorkshopPagedListTest {

    private val all = (1..45).map { DesignWorkshopDto(id = "w$it", title = "Workshop $it") }

    private val calls = mutableListOf<Triple<Int, Int, String?>>()
    private val fetch: suspend (Int, Int, String?) -> DesignWorkshopPageDto = { page, size, search ->
        calls += Triple(page, size, search)
        val hits = all.filter { search == null || it.title.contains(search, ignoreCase = true) }
        DesignWorkshopPageDto(items = hits.drop((page - 1) * size).take(size), total = hits.size, page = page, pageSize = size)
    }

    private fun seeded(): DwWorkshopPagedList = DwWorkshopPagedList(20).also { it.seed(all.take(20), all.size) }

    @Test
    fun loadMoreAppendsUntilEveryWorkshopIsHere() = runBlocking {
        val list = seeded()
        assertTrue(list.hasMore)
        list.loadMore(this, fetch)
        list.awaitIdle()
        assertEquals(40, list.rows.size)
        list.loadMore(this, fetch)
        list.awaitIdle()
        assertEquals(45, list.rows.size)
        assertFalse(list.hasMore)
        val done = list.loadMoreAction(this, fetch)
        assertEquals("no footer once the last page is in", done.total, done.shown)
        assertFalse(done.failed)
        assertEquals(listOf(2, 3), calls.map { it.first })
    }

    private suspend fun DwWorkshopPagedList.awaitIdle() {
        repeat(200) {
            kotlinx.coroutines.delay(10)
            if (!loading && calls.isNotEmpty()) return
        }
    }
}
