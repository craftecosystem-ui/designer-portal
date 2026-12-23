package com.designprototype.workshop.questionnaire.portal

import com.designprototype.workshop.data.AadhaarAtRest
import com.designprototype.workshop.data.ArtisanCreateRequest
import com.designprototype.workshop.questionnaire.ui.ArtisanHome
import com.designprototype.workshop.questionnaire.ui.NewArtisan
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

class QuestionnairePortalTest {
    private object ReversingSealer : AadhaarAtRest.Sealer {
        override fun seal(plain: ByteArray): ByteArray = plain.reversedArray()
        override fun open(sealed: ByteArray): ByteArray = sealed.reversedArray()
    }

    @Before fun sealer() {
        AadhaarAtRest.sealerForTests = ReversingSealer
    }

    @After fun restore() {
        AadhaarAtRest.sealerForTests = null
    }

    @Test fun `an artisan registered on the phone needs what the server needs, and travels as the create body`() {
        val home = ArtisanHome(state = "West Bengal", district = "Bankura", latitude = 23.25, longitude = 87.07)
        val withNumber = NewArtisan(name = "Meena", place = "Bankura", aadhaar = "1234 5678 9012", dos = "a", donts = "b")
        assertFalse(withNumber.valid)
        assertFalse(withNumber.copy(aadhaar = "", aadhaarNotShared = true, home = home, craftId = "c1").valid)
        val complete = withNumber.copy(home = home, craftId = "c1")
        assertTrue(complete.valid)
        val body = QuestionnairePortal.json.decodeFromString(ArtisanCreateRequest.serializer(), QuestionnairePortal.openedArtisanBody(QuestionnairePortal.artisanCreateJson(complete, "w1")))
        assertEquals("123456789012", body.aadhaarNumber)
        assertEquals("w1", body.designWorkshopId)
        assertEquals("c1", body.craftId)
        assertEquals(listOf("West Bengal", "Bankura"), listOf(body.location?.state, body.location?.district))
    }

    @Test fun `a registration queued by an older build without a home is completed in place and keeps its workshop`() {
        val queued = """{"name":"Meena","place":"Bankura","aadhaarNumber":"123456789012","dos":"a","donts":"b","designWorkshopId":"w1","status":"PENDING"}"""
        val reopened = QuestionnairePortal.queuedArtisan(queued)!!
        assertFalse(reopened.hasHomeAndCraft)
        val fixed = reopened.copy(home = ArtisanHome("West Bengal", "Bankura", 23.25, 87.07), craftId = "c1")
        val body = QuestionnairePortal.json.decodeFromString(ArtisanCreateRequest.serializer(), QuestionnairePortal.openedArtisanBody(QuestionnairePortal.fixedArtisanJson(queued, fixed)))
        assertEquals("w1", body.designWorkshopId)
        assertEquals("123456789012", body.aadhaarNumber)
        assertEquals("Bankura", body.location?.district)
    }

    @Test fun `the answer box gives plain words always, and its document only when formatted`() {
        assertEquals(QuestionnairePortal.AnswerParts("Teak and sal", null), QuestionnairePortal.answerParts("Teak and sal"))
        val doc = com.designprototype.workshop.ui.recordStoredKeepingFormat(
            com.designprototype.workshop.ui.recordDocFromStored("Teak").let { d ->
                d.copy(blocks = d.blocks.map { b -> b.copy(spans = b.spans.map { it.copy(marks = setOf(com.designprototype.workshop.report.Mark.BOLD)) }) })
            }
        )!!
        val parts = QuestionnairePortal.answerParts(doc)
        assertEquals(doc, parts.richText)
        assertFalse(parts.text.contains("{"))
        assertTrue(parts.text.contains("Teak"))
    }
}
