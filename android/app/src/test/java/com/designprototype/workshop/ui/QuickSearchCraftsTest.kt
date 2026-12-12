package com.designprototype.workshop.ui

import com.designprototype.workshop.data.CraftDto
import com.designprototype.workshop.data.PageResponse
import com.designprototype.workshop.data.SearchResultsDto
import com.designprototype.workshop.data.SearchTotalsDto
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class QuickSearchCraftsTest {
    private val namda = CraftDto(id = "c1", name = "Namda Craft", category = "Textiles", place = "Kashmir")
    private val kalamkari = CraftDto(id = "c2", name = "Kalamkari", localName = "కలంకారి")

    private fun crafts(vararg items: CraftDto, total: Int = items.size): suspend (Int, Int) -> PageResponse<CraftDto> =
        { page, size -> PageResponse(items.toList(), total, page, size, 1) }

    @Test
    fun `everything search for ka lists crafts beside the records`() = runBlocking {
        var askedTypes: List<String>? = listOf("unset")
        val result = searchWithCrafts(SearchFilters(query = "ka"), null, 1, 8, crafts(namda, kalamkari, total = 36)) { types ->
            askedTypes = types
            SearchResultsDto(totals = SearchTotalsDto(), total = 0)
        }
        assertNull(askedTypes)
        assertEquals(36, result.totals.crafts)
        val bucket = result.toSearchBuckets().first { it.recordType == SearchRecordTypes.CRAFT }
        assertEquals("Crafts", bucket.title)
        assertEquals(36, bucket.total)
        assertEquals(listOf("Namda Craft", "Kalamkari"), bucket.rows.map { it.title })
        assertEquals("Textiles · Kashmir", bucket.rows.first().subtitle)
    }

    @Test
    fun `a failed craft lookup keeps the record results`() = runBlocking {
        val records = SearchResultsDto(total = 3, totals = SearchTotalsDto(artisans = 3))
        val result = searchWithCrafts(SearchFilters(query = "ka"), null, 1, 8, { _, _ -> error("offline") }) { records }
        assertEquals(records, result)
    }
}
