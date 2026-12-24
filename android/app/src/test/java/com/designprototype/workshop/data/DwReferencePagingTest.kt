package com.designprototype.workshop.data

import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertSame
import org.junit.Assert.assertTrue
import org.junit.Test

class DwReferencePagingTest {

    private val crafts = (1..459).map { DwReferenceOption(id = "c$it", label = "Craft $it") }

    private fun server(rows: List<DwReferenceOption>, calls: MutableList<Pair<Int, Int>>) =
        { offset: Int, limit: Int ->
            calls += offset to limit
            val page = rows.drop(offset).take(limit)
            DwReferenceResponseDto(options = page, truncated = offset + limit < rows.size)
        }

    @Test
    fun `all 459 crafts are read, in pages of 200, and the list is whole`() = runBlocking {
        val calls = mutableListOf<Pair<Int, Int>>()
        val fetch = server(crafts, calls)
        val pages = dwReadAllReferencePages { o, l -> fetch(o, l) }
        assertEquals(459, pages.options.size)
        assertEquals(crafts.map { it.id }, pages.options.map { it.id })
        assertTrue(pages.complete)
        assertEquals(listOf(0 to 200, 200 to 200, 400 to 200), calls)
    }

    @Test
    fun `every page of a list route is read`() = runBlocking {
        val rows = (1..1200).toList()
        val seen = mutableListOf<Int>()
        val all = readAllListPages { page ->
            seen += page
            val items = rows.drop((page - 1) * 500).take(500)
            PageResponse(items = items, total = rows.size, page = page, pageSize = 500, pages = 3)
        }
        assertEquals(rows, all)
        assertEquals(listOf(1, 2, 3), seen)
    }
}
