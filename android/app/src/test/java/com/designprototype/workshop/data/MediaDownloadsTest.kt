package com.designprototype.workshop.data

import java.util.Calendar
import java.util.TimeZone
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class MediaDownloadsTest {

    private val zone: TimeZone = TimeZone.getTimeZone("Asia/Kolkata")

    private fun at(year: Int, month: Int, day: Int, hour: Int, minute: Int, second: Int): Long =
        Calendar.getInstance(zone).apply {
            clear()
            set(year, month - 1, day, hour, minute, second)
        }.timeInMillis

    private val now = at(2026, 10, 16, 14, 30, 5)

    private fun name(displayName: String?, mime: String?, captured: Long? = null) =
        MediaDownloads.downloadFileName(displayName, mime, captured, nowMillis = now, zone = zone)

    @Test
    fun aNameIsMadeSafeForAFileSystem() {
        assertEquals("a-b-c-.png", name("a/b:c*?\"<>|.png", "image/png"))
        assertEquals("hidden.pdf", name("..hidden.pdf", "application/pdf"))
    }

    @Test
    fun theOutboxTrayCarriesEachQueuedFileButNeverTheBody() {
        val entry = PendingEntry(
            id = "e1",
            type = "artisan",
            label = "Artisan · Giriraj",
            payloadJson = "{\"aadhaarNumber\":\"secret\"}",
            media = listOf(
                PendingMedia(localPath = "/data/outbox/a.m4a", originalFilename = "a.m4a", mimeType = "audio/mp4", mediaType = "AUDIO"),
            ),
            createdAt = "2026-10-16T09:00:00Z",
            failure = "Refused",
        )
        val row = outboxFailureRows(listOf(entry)).single()
        assertEquals(listOf(OutboxQueuedFile("/data/outbox/a.m4a", "a.m4a", "audio/mp4")), row.files)
    }
}
