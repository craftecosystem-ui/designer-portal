package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.data.DesignerProfileDto
import com.designprototype.workshop.report.Mark
import com.designprototype.workshop.report.RichBlock
import com.designprototype.workshop.report.RichDoc
import com.designprototype.workshop.report.RichSpan
import com.designprototype.workshop.ui.recordDocFromStored
import com.designprototype.workshop.ui.recordStoredKeepingFormat
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class DesignerProfileScreenTest {

    @Test
    fun `saving an untouched profile hands the formatted address back byte for byte`() {
        val document = """{"blocks":[{"kind":"PARAGRAPH","spans":""" +
            """[{"text":"12 Nagar Road, "},{"text":"Bagru","marks":["BOLD"]}]}]}"""
        val stored = DesignerProfileDto(displayName = "Meera Nair", addressLine = document)
        val form = stored.toForm()

        assertEquals(document, form.addressLine)
        assertEquals(document, form.toBody(form, document).addressLine)

        val elsewhere = form.copy(department = "Textile Design")
        assertEquals(document, elsewhere.toBody(form, document).addressLine)

        val respelt = """{ "blocks": [ { "spans": [ {"text":"12 Nagar Road, "}, """ +
            """{"marks":["BOLD"],"text":"Bagru"} ], "kind": "PARAGRAPH" } ] }"""
        assertEquals(document, form.copy(addressLine = respelt).toBody(form, document).addressLine)
    }

    @Test
    fun `formatting typed on the handset round-trips through the column`() {
        val typed = RichDoc(
            blocks = listOf(
                RichBlock(spans = listOf(RichSpan("12 Nagar Road, "), RichSpan("Bagru", setOf(Mark.BOLD)))),
                RichBlock(spans = listOf(RichSpan("Jaipur 303007", setOf(Mark.ITALIC)))),
            ),
        )
        val saved = recordStoredKeepingFormat(typed)!!
        assertTrue("a bolded address must be stored as a document: $saved", saved.startsWith("{\"blocks\""))
        assertEquals(typed, recordDocFromStored(saved))
        assertEquals("it must be stable on a second save", saved, recordStoredKeepingFormat(recordDocFromStored(saved)))

        val web = """{"blocks":[{"kind":"PARAGRAPH","spans":[{"text":"12 Nagar Road, "},""" +
            """{"text":"Bagru","marks":["BOLD"]}]},{"kind":"PARAGRAPH","spans":""" +
            """[{"text":"Jaipur 303007","marks":["ITALIC"]}]}]}"""
        assertEquals(web, saved)

        val form = DesignerProfileDto(addressLine = "12 Nagar Road").toForm()
        assertEquals(saved, form.copy(addressLine = saved).toBody(form, "12 Nagar Road").addressLine)

        val plain = RichDoc(blocks = listOf(RichBlock(spans = listOf(RichSpan("12 Nagar Road, Bagru")))))
        assertEquals("12 Nagar Road, Bagru", recordStoredKeepingFormat(plain))
        assertEquals(null, recordStoredKeepingFormat(RichDoc()))

        assertEquals("12 Nagar Road, Bagru Jaipur 303007", designerProfileAddressText(saved))
    }
}
