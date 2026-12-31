package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Test

class OutboxBannerTest {

    private fun entry(
        id: String,
        type: String,
        label: String,
        failure: String? = null,
        failedAt: String? = null,
        createdAt: String = "2026-08-20T10:00:00Z",
        targetId: String? = null,
        skewRun: String? = null,
        media: List<PendingMedia> = emptyList(),
    ) = PendingEntry(
        id = id,
        type = type,
        payloadJson = """{"secret":"an artisan's identity answers live in here"}""",
        label = label,
        media = media,
        createdAt = createdAt,
        targetId = targetId,
        failure = failure,
        failedAt = failedAt,
        skewRun = skewRun,
    )

    @Test
    fun `interview sessions are counted while nothing can be sent, beside the entries of another account`() {
        val counts = OutboxCounts(waiting = 0, refused = 0, otherAccount = 1, sessions = 2)
        val lines = outboxDeviceBanner(counts, online = false)?.lines.orEmpty().map { it.text }
        assertEquals("2 interview sessions saved on this phone — will be sent when you have a signal.", lines.first())
        assertEquals(2, lines.size)
        assertEquals(1, outboxDeviceBanner(counts, online = true)?.lines?.size)
        assertEquals(null, outboxDeviceBanner(OutboxCounts(waiting = 0, refused = 0, sessions = 1), online = true))
    }

    @Test
    fun `the tray lists only refusals, newest first, and never the payload`() {
        val rows = outboxFailureRows(
            listOf(
                entry("a", "artisan", "Rekha Devi", failure = "Duplicate", failedAt = "2026-08-21T09:00:00Z"),
                entry("b", "craft", "Bidri", failure = null),
                entry("c", "product", "Bowl", failure = "Refused", failedAt = "2026-08-22T09:00:00Z"),
            )
        )
        assertEquals(listOf("c", "a"), rows.map { it.entryId })
        rows.forEach { row ->
            assertFalse(
                "the tray must not carry the record's body",
                row.reason.contains("identity answers") || row.label.contains("identity answers"),
            )
        }
    }
}
