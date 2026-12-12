package com.designprototype.workshop

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Test

class AdminHubEntryTest {

    private fun labels(isMasterAdmin: Boolean, canReview: Boolean): List<String> =
        adminHubEntriesFor(isMasterAdmin = isMasterAdmin, canReview = canReview).map { it.label }

    @Test
    fun `opening the API keys tile did not open anything else`() {
        val forAdmin = adminHubEntriesFor(isMasterAdmin = false, canReview = true)
        assertFalse("GET/PUT /settings is require_master_admin", AdminHubEntry.SETTINGS in forAdmin)
        assertFalse("GET /feedback is require_master_admin", AdminHubEntry.FEEDBACK in forAdmin)
    }

    @Test
    fun `masterOnly names exactly the require_master_admin resources`() {
        assertEquals(
            "masterOnly must mirror deps.require_master_admin exactly",
            setOf(AdminHubEntry.FEEDBACK, AdminHubEntry.SETTINGS),
            AdminHubEntry.entries.filter { it.masterOnly }.toSet()
        )
    }

    @Test
    fun `an admin who cannot review loses the review tool and nothing else`() {
        val withReview = labels(isMasterAdmin = false, canReview = true)
        val withoutReview = labels(isMasterAdmin = false, canReview = false)
        assertEquals(
            listOf(AdminHubEntry.REVIEWS.label),
            withReview.filterNot { it in withoutReview }
        )
    }

    @Test
    fun `the master admin is offered every tool there is`() {
        assertEquals(
            AdminHubEntry.entries.toList(),
            adminHubEntriesFor(isMasterAdmin = true, canReview = true)
        )
    }
}
