package com.designprototype.workshop.questionnaire.ui

import com.designprototype.workshop.questionnaire.QFeature
import com.designprototype.workshop.questionnaire.data.QRecording
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class UploadFeedbackModelsTest {
    @QFeature("Q4")
    @Test fun `the server's mayChangeTakes decides for researchers, the uploader and admins always may`() {
        val take = QRecording(id = "r1", recordedBy = com.designprototype.workshop.questionnaire.data.QUserRef("u-up", "Nandini"))
        assertFalse(SectionCover.mayChange(take, "u-res", isAdmin = false, researcherIds = listOf("u-res"), mayChangeTakes = false))
        assertTrue(SectionCover.mayChange(take, "u-other", isAdmin = false, researcherIds = emptyList(), mayChangeTakes = true))
        assertTrue(SectionCover.mayChange(take, "u-up", isAdmin = false, researcherIds = emptyList(), mayChangeTakes = false))
        assertTrue(SectionCover.mayChange(take, "u-x", isAdmin = true, researcherIds = emptyList(), mayChangeTakes = false))
    }
}
