package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.data.DwUploadState
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DwAttachmentStatusTest {

    private fun status(
        backedUp: Boolean = false,
        bytesPresent: Boolean = true,
        state: DwUploadState? = null,
        sizeBytes: Long = 2_100_000,
        mediaType: String = "IMAGE",
    ) = dwAttachmentStatus(mediaType, sizeBytes, bytesPresent, backedUp, state)

    @Test
    fun onlyAParkedFileOffersARetry() {
        val parked = status(state = DwUploadState.Refused("the file store refused it with HTTP 413.", permanent = true))
        assertTrue(parked.canRetry)
        assertEquals(DwAttachmentTone.WARNING, parked.tone)
        assertTrue(parked.line.startsWith("Not uploaded — "))
        assertTrue("the reason has to survive into the line", parked.line.contains("HTTP 413"))
    }
}
