package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Test

class ConnectivityBannersTest {

    private fun entry(id: String, createdAt: String, owner: String? = "me", failure: String? = null) = PendingEntry(
        id = id,
        type = OFFLINE_MEDIA_ONLY,
        payloadJson = "",
        label = "Upload $id",
        media = listOf(PendingMedia("/data/outbox/media/$id.jpg", "$id.jpg", "image/jpeg", "photo")),
        createdAt = createdAt,
        targetId = "rec-$id",
        ownerUserId = owner,
        failure = failure,
    )

    @Test
    fun `the tray lists this account's waiting entries, oldest first, with their files and status`() {
        val rows = outboxWaitingRows(
            listOf(
                entry("b", "2026-10-17T05:00:00Z"),
                entry("a", "2026-10-17T04:00:00Z"),
                entry("refused", "2026-10-17T03:00:00Z", failure = "Too large"),
                entry("theirs", "2026-10-17T02:00:00Z", owner = "someone-else"),
            ),
            signedInUserId = "me",
            online = false,
        )
        assertEquals(listOf("a", "b"), rows.map { it.entryId })
        assertEquals("Waiting for a signal", rows.first().status)
        assertEquals(listOf("a.jpg"), rows.first().files.map { it.name })
        assertEquals("/data/outbox/media/a.jpg", rows.first().files.single().localPath)
    }
}
