package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DwUnsentDeletionTest {

    private fun status(
        pendingStages: Int = 0,
        pendingMedia: Int = 0,
        failedStages: Int = 0,
        failedMedia: Int = 0,
        refusedAnswers: Int = 0,
        unsentDeletions: Int = 0,
    ) = WorkshopSyncStatus(
        workshopId = "w1",
        remoteId = "srv-1",
        pendingStages = pendingStages,
        pendingMedia = pendingMedia,
        pendingMediaBytes = 0,
        failedStages = failedStages,
        failedMedia = failedMedia,
        problems = emptyList(),
        lastSuccessAt = null,
        lastError = null,
        releasableMedia = 0,
        releasableBytes = 0,
        refusedAnswers = refusedAnswers,
        unsentDeletions = unsentDeletions,
    )

    @Test
    fun `a workshop holding a deletion it cannot send is NOT backed up`() {
        assertFalse(status(unsentDeletions = 1).isFullySynced)
        assertTrue("and everything else really is clean, which is why nothing else caught it",
            status().isFullySynced)
    }
}
