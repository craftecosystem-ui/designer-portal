package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DwDeviceSyncBannerTest {

    @Test
    fun `a refusal is never described as waiting for a connection`() {
        val banner = dwDeviceSyncBanner(
            workshops = 1, stages = 0, files = 0, bytesText = "0 B",
            failures = 0, refusedAnswers = 2,
        )!!
        assertFalse(
            "the headline fell through to the pending default:\n${banner.headline}",
            banner.headline == "Waiting to upload",
        )
        assertEquals("2 answers not accepted", banner.headline)
        assertFalse(
            "a refusal is not a signal problem and must not wear the cloud-off icon",
            banner.waiting,
        )
        assertFalse(
            "the sentence that sent a designer looking for signal:\n${banner.detail}",
            banner.detail.contains("uploads whenever there is a connection"),
        )
        assertTrue(
            "it has to say the refusal will not fix itself:\n${banner.detail}",
            banner.detail.contains("they will not upload by themselves"),
        )
        assertTrue(
            "and where the rest of the work is:\n${banner.detail}",
            banner.detail.contains("Everything else is saved online"),
        )
    }
}
