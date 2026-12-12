package com.designprototype.workshop.data

import org.junit.Assert.assertTrue
import org.junit.Test

class OfflineQueueMessageTest {

    private fun result(files: Int, unreadable: List<String> = emptyList()) =
        OfflineQueueResult(entryId = "e1", queuedFiles = files, unreadableFiles = unreadable)

    @Test
    fun `an unreadable capture is NAMED, and the record is still called safe`() {
        val text = offlineSavedMessage(
            result(files = 6, unreadable = listOf("IMG_2201.jpg", "clip-4.m4a")),
            isCorrection = false,
        )
        assertTrue(text.contains("IMG_2201.jpg"))
        assertTrue(text.contains("clip-4.m4a"))
        assertTrue("the count is there too, for a long list", text.contains("2 files"))
        assertTrue(
            "the record IS safe and saying so is what stops the designer re-typing it:\n$text",
            text.contains("the record is safe"),
        )
        assertTrue(
            "and the captures are not, said while they can still be taken again:\n$text",
            text.contains("Take them again if you still can"),
        )
    }
}
