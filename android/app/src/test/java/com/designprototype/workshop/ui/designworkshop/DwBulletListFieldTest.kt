package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.data.DwFieldType
import com.designprototype.workshop.data.EntityDto
import com.designprototype.workshop.data.FieldDto
import com.designprototype.workshop.data.SchemaResponse
import com.designprototype.workshop.data.entity
import com.designprototype.workshop.data.liveFields
import com.designprototype.workshop.ui.joinNumbered
import com.designprototype.workshop.ui.numberedRowsAfterEdit
import com.designprototype.workshop.ui.splitNumbered
import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class DwBulletListFieldTest {

    @Test
    fun `the numbered-points codec round-trips and drops blank rows`() {
        assertEquals(listOf("do not wash hot", "dry in shade"), splitNumbered("do not wash hot\ndry in shade"))
        assertEquals("do not wash hot\ndry in shade", joinNumbered(listOf("do not wash hot", "dry in shade")))
        assertEquals("a\nb", joinNumbered(listOf("a", "b", "")))
        assertEquals("a\nb", joinNumbered(listOf(" a ", "b", "   ")))
        assertEquals("", joinNumbered(listOf("")))
        assertEquals("", joinNumbered(emptyList()))
        assertEquals(listOf(""), splitNumbered(null))
        assertEquals(listOf(""), splitNumbered(""))
        val stored = "one\ntwo\nthree"
        assertEquals(stored, joinNumbered(splitNumbered(stored)))
    }

    @Test
    fun `a locked row set never grows or shifts under an in-flight dictation`() {
        val rows = listOf("soaking", "printing")
        val locked = numberedRowsAfterEdit(rows, 0, "soaking\nrinsing", rowsLocked = true)
        assertEquals(rows.size, locked.size)
        assertEquals(listOf("soaking rinsing", "printing"), locked)
        assertEquals("printing", locked[1])
        assertEquals(
            listOf("soaking", "rinsing", "printing"),
            numberedRowsAfterEdit(rows, 0, "soaking\nrinsing", rowsLocked = false)
        )
        assertEquals(listOf("soaking", "printing now"), numberedRowsAfterEdit(rows, 1, "printing now", rowsLocked = true))
    }
}
