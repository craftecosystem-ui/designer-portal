package com.designprototype.workshop.ui

import com.designprototype.workshop.data.ApiClient
import com.designprototype.workshop.data.SearchResultsDto
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class SearchReachTest {
    private fun artisans(total: Int, page: Int, size: Int): SearchResultsDto {
        val from = (page - 1) * size
        val rows = (from until minOf(total, from + size)).joinToString(",") { i ->
            """{"id":"a${i + 1}","name":"Artisan ${i + 1}","place":"Kutch","status":"APPROVED"}"""
        }
        return ApiClient.json.decodeFromString(
            SearchResultsDto.serializer(),
            """{"page":$page,"pageSize":$size,"artisans":[$rows],"totals":{"artisans":$total},"total":$total}""",
        )
    }

    @Test fun `show all pages a quick search to its thirty-first record`() = runBlocking {
        val asked = mutableListOf<Pair<List<String>?, Int>>()
        val state = SearchAllState(SearchFilters(types = setOf(SearchRecordTypes.ARTISAN))) { types, page, size ->
            asked += types to page
            artisans(31, page, size)
        }
        state.start()
        assertEquals(31, state.total)
        assertEquals(20, state.shown)
        assertTrue(state.sections.single().more)
        state.more(SearchRecordTypes.ARTISAN)
        assertEquals(31, state.shown)
        assertEquals("a31", state.sections.single().rows.last().id)
        assertFalse(state.sections.single().more)
        state.more(SearchRecordTypes.ARTISAN)
        assertEquals(listOf(listOf("artisans") to 1, listOf("artisans") to 2), asked)
    }

    @Test fun `six hundred and forty-nine matches under one type page in twenties to the end`() {
        val group = com.designprototype.workshop.data.UnifiedSearchGroupDto(type = "media", label = "Media", total = 649)
        var loaded = (1..5).map { com.designprototype.workshop.data.UnifiedSearchItemDto(type = "media", id = "m$it") }
        assertTrue(DataSearchRules.more(null, listOf(group), loaded))
        loaded = emptyList()
        var pages = 0
        while (pages == 0 || DataSearchRules.more("media", listOf(group), loaded)) {
            val from = pages * DataSearchRules.TYPE_LIMIT
            loaded = loaded + (from until minOf(649, from + DataSearchRules.TYPE_LIMIT)).map { com.designprototype.workshop.data.UnifiedSearchItemDto(type = "media", id = "m${it + 1}") }
            pages++
        }
        assertEquals(649, loaded.size)
        assertEquals(33, pages)
    }
}
