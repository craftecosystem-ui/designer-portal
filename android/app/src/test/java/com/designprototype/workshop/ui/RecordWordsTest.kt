package com.designprototype.workshop.ui

import org.junit.Test
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull

class RecordWordsTest {
    @Test
    fun storedCodesAndFieldNamesAreShownInWords() {
        assertEquals("Finished good", recordWords("FINISHED_GOOD"))
        assertEquals("Other", recordWords("OTHER"))
        assertEquals("Brass Lamp", recordWords("Brass Lamp"))
        assertNull(recordWords(" "))
        assertEquals("Artisan", recordFieldName("artisanId"))
        assertEquals("Crafts", recordFieldName("craftIds"))
        assertEquals("Selling Price", recordFieldName("sellingPrice"))
        assertEquals("All product records, newest first.", allRecordsLine(SearchRecordTypes.PRODUCT))
        assertEquals("All records, newest first.", allRecordsLine("other"))
    }
}
