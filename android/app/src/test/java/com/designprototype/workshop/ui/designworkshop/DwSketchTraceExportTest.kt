package com.designprototype.workshop.ui.designworkshop

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DwSketchTraceExportTest {

    @Test
    fun `no two saved formats from one photograph share a file name`() {
        val names = DW_TRACE_EXPORT_FORMATS.map { format ->
            dwTraceExportFileName("sheet.jpg", format.extension, dwTraceSaveSuffix(format))
        }
        assertEquals(names.toString(), names.size, names.toSet().size)

        val attachedPng = dwTraceExportFileName("sheet.jpg", "png", DW_TRACE_ATTACH_SUFFIX)
        val savedPng = dwTraceExportFileName(
            "sheet.jpg",
            "png",
            dwTraceSaveSuffix(dwTraceExportFormat("png")!!),
        )
        assertEquals("sheet-line-art.png", attachedPng)
        assertEquals("sheet-traced.png", savedPng)
    }

    @Test
    fun `the provenance note names the photograph and the counts`() {
        val note = dwTraceProvenanceNote("/storage/emulated/0/DCIM/sheet.jpg", 193, 812)
        assertTrue(note.contains("sheet.jpg"))
        assertFalse("the path must not travel into the file", note.contains("/storage/"))
        assertTrue(note.contains("193 paths"))
        assertTrue(note.contains("812 nodes"))
    }
}
