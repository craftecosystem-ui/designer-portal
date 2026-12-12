package com.designprototype.workshop.data

import com.designprototype.workshop.qLiveSource
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ReportStoresAccountScopeTest {

    @Test
    fun `only the owning account is served a copy`() {
        assertTrue(dwCacheReadableBy("usr_a", "usr_a"))
        assertFalse(dwCacheReadableBy("usr_a", "usr_b"))
        assertFalse(dwCacheReadableBy("usr_a", null))
        assertFalse(dwCacheReadableBy("", "usr_a"))
    }

    @Test
    fun `every reader and writer names the account`() {
        val q = qLiveSource("app/src/main/java/com/designprototype/workshop/data/DwQuestionnaireStore.kt").readText()
        val t = qLiveSource("app/src/main/java/com/designprototype/workshop/data/DwTranscriptStore.kt").readText()
        assertTrue(q.contains("suspend fun load(context: Context, workshopId: String, viewerId: String?)"))
        assertTrue(t.contains("suspend fun load(context: Context, workshopId: String, viewerId: String?)"))
        assertTrue(q.contains("dwCacheReadableBy(it.ownerUserId, viewerId)"))
        assertTrue(t.contains("dwCacheReadableBy(it.ownerUserId, viewerId)"))
    }
}
