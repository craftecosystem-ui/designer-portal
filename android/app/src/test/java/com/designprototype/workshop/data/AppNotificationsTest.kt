package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class AppNotificationsTest {

    private fun notice(id: String, read: Boolean = false) =
        AppNotificationDto(id = id, kind = "REVIEW_SENT_BACK", title = "Notice $id", read = read, createdAt = "2026-10-17T12:00:00Z")

    private fun page(vararg items: AppNotificationDto) = NotificationPageDto(items = items.toList(), unreadCount = items.count { !it.read })

    @Test
    fun `a mark made offline is not undone by the next sync`() {
        val local = NotificationInboxRules.markRead(NotificationInbox(userId = "u", items = listOf(notice("a"), notice("b"))), listOf("a"), "now")
        assertEquals(listOf("a"), local.pendingReadIds)
        val merged = NotificationInboxRules.merge(local, page(notice("a"), notice("b"), notice("c")), "later")
        assertEquals(listOf(true, false, false), merged.items.map { it.read })
        assertEquals(2, NotificationInboxRules.unread(merged))
        val all = NotificationInboxRules.markAllRead(merged, "now")
        assertFalse("an all-mark is queued as ids, never as all", all.pendingReadAll)
        assertEquals(listOf("a", "b", "c"), all.pendingReadIds.sorted())
        assertEquals(0, NotificationInboxRules.unread(NotificationInboxRules.merge(all, page(notice("a"), notice("b"), notice("c")), "x")))
        val body = NotificationInboxRules.replayBody(all)!!
        assertFalse(body.all)
        val replayed = NotificationInboxRules.replayed(all, body, sentLegacyAll = false)
        assertTrue(replayed.pendingReadIds.isEmpty())
        assertNull(NotificationInboxRules.replayBody(replayed))
    }

    @Test
    fun `a tap made while the replay is in flight is not wiped by it`() {
        val start = NotificationInbox(userId = "u", items = listOf(notice("a"), notice("x")), seeded = true)
        val before = NotificationInboxRules.markRead(start, listOf("a"), "t0")
        val sent = NotificationInboxRules.replayBody(before)!!
        assertEquals(listOf("a"), sent.ids)
        val during = NotificationInboxRules.markRead(before, listOf("x"), "t1")
        val after = NotificationInboxRules.replayed(during, sent, sentLegacyAll = false)
        assertEquals(listOf("x"), after.pendingReadIds)
        val merged = NotificationInboxRules.merge(after, page(notice("a", read = true), notice("x")), "t2")
        assertEquals(listOf(true, true), merged.items.map { it.read })
        assertEquals(listOf("x"), NotificationInboxRules.replayBody(merged)!!.ids)
    }

    @Test
    fun `mark all offline leaves a notice that arrived later unread and alerts it`() {
        val held = NotificationInboxRules.remember(NotificationInbox(userId = "u", items = listOf(notice("a"), notice("b"))))
        val all = NotificationInboxRules.markAllRead(held, "t0")
        val merged = NotificationInboxRules.merge(all, page(notice("new"), notice("a"), notice("b")), "t1")
        assertEquals(listOf(false, true, true), merged.items.map { it.read })
        assertEquals(listOf("new"), NotificationInboxRules.freshAlerts(all, merged).map { it.id })
        assertEquals(listOf("a", "b"), NotificationInboxRules.replayBody(merged)!!.ids.sorted())
    }

    @Test
    fun `an old file's all-mark replays as the ids it covered`() {
        val legacy = NotificationInbox(
            userId = "u", items = listOf(notice("a", read = true), notice("b", read = true)), pendingReadAll = true, seeded = true,
        )
        val body = NotificationInboxRules.replayBody(legacy)!!
        assertFalse(body.all)
        assertEquals(listOf("a", "b"), body.ids)
        val merged = NotificationInboxRules.merge(legacy, page(notice("new"), notice("a"), notice("b")), "t1")
        assertEquals("only what the device held is covered", listOf(false, true, true), merged.items.map { it.read })
        val done = NotificationInboxRules.replayed(merged, body, sentLegacyAll = true)
        assertFalse(done.pendingReadAll)
        assertNull(NotificationInboxRules.replayBody(done))
    }

    @Test
    fun `a long queue is sent within the server's ceiling`() {
        val ids = (1..NotificationInboxRules.MAX_IDS_PER_MARK + 20).map { "n$it" }
        val inbox = NotificationInbox(userId = "u", pendingReadIds = ids)
        val body = NotificationInboxRules.replayBody(inbox)!!
        assertEquals(NotificationInboxRules.MAX_IDS_PER_MARK, body.ids.size)
        assertEquals(20, NotificationInboxRules.replayed(inbox, body, sentLegacyAll = false).pendingReadIds.size)
    }

    @Test
    fun `the first sync alerts nothing and nothing is alerted twice`() {
        val empty = NotificationInbox(userId = "u")
        val first = NotificationInboxRules.merge(empty, page(notice("a"), notice("b")), "t1")
        assertTrue("a phone signing in must not buzz with history", NotificationInboxRules.freshAlerts(empty, first).isEmpty())
        val seeded = NotificationInboxRules.remember(first)
        assertTrue(seeded.seeded)
        val second = NotificationInboxRules.merge(seeded, page(notice("c"), notice("a"), notice("b"), notice("r", read = true)), "t2")
        assertEquals(listOf("c"), NotificationInboxRules.freshAlerts(seeded, second).map { it.id })
        val third = NotificationInboxRules.merge(NotificationInboxRules.remember(second), page(notice("c"), notice("a")), "t3")
        assertTrue(NotificationInboxRules.freshAlerts(NotificationInboxRules.remember(second), third).isEmpty())
    }

    @Test
    fun `only a lasting refusal drops a queued mark`() {
        assertTrue(NotificationInboxRules.replayRefusedForGood(404))
        assertTrue(NotificationInboxRules.replayRefusedForGood(422))
        assertFalse("an expired sign-in keeps the mark", NotificationInboxRules.replayRefusedForGood(401))
        assertFalse(NotificationInboxRules.replayRefusedForGood(503))
        assertFalse("a dropped connection keeps the mark", NotificationInboxRules.replayRefusedForGood(null))
    }
}
