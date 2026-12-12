package com.designprototype.workshop.ui.questionnaires

import com.designprototype.workshop.data.QuestionnaireSaveRefusal
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class QuestionnaireMergeOfferTest {

    private fun duplicateSet(id: String? = "iv-d", title: String? = "D Black Pottery") =
        QuestionnaireSaveRefusal(
            message = "Another interview already covers exactly this set of artisans.",
            code = "duplicate_artisan_set",
            holderId = id,
            holderTitle = title,
        )

    @Test
    fun `the offer names the holder, in the heading and on the button`() {
        val offer = questionnaireMergeOffer(duplicateSet(), answeredQuestions = 4, pendingUploads = 0)
        assertNotNull(offer)
        offer!!
        assertEquals("iv-d", offer.targetId)
        assertEquals("D Black Pottery", offer.targetTitle)
        assertTrue(offer.heading.contains("D Black Pottery"))
        assertTrue(offer.confirmLabel.contains("D Black Pottery"))
    }

    @Test
    fun `some other refusal is never turned into a fold`() {
        val unrelated = QuestionnaireSaveRefusal(
            message = "Another interview already covers exactly this set of artisans.",
            code = null,
            holderId = "iv-d",
            holderTitle = "D Black Pottery",
        )
        assertNull(questionnaireMergeOffer(unrelated, answeredQuestions = 2, pendingUploads = 0))
    }
}
