package com.designprototype.workshop.explorer

import com.designprototype.workshop.explorer.data.ExplorerEntry
import com.designprototype.workshop.explorer.data.ExplorerJson
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class ExplorerRowMetaTest {
    @QFeature("X2")
    @Test fun `the new tree fields decode and stay optional`() {
        val e = ExplorerJson.decodeFromString(ExplorerEntry.serializer(), """{"name":"B","path":"b","kind":"folder","count":5,"bytes":null}""")
        assertEquals(5, e.count)
        assertNull(e.bytes)
        assertNull(e.capturedAt)
    }
}
