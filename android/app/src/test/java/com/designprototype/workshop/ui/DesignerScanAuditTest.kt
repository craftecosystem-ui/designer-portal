package com.designprototype.workshop.ui

import com.designprototype.workshop.data.ScanAction
import com.designprototype.workshop.data.ScanCopy
import com.designprototype.workshop.data.ScanOutcome
import com.designprototype.workshop.data.ScanOutcomeKind
import com.designprototype.workshop.data.ScanTarget
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertSame
import org.junit.Test

class DesignerScanAuditTest {
    private val peer = ScanOutcome(
        ScanOutcomeKind.ADD_FROM_PEER,
        ScanCopy.FROM_PEER,
        action = ScanAction.Add(ScanCopy.ADD_ARTISAN, ScanTarget.AddFromPeer("FR1:card")),
    )

    @Test
    fun `a peer card offers Add only to an account that may create an artisan`() {
        assertSame(peer, designerScanOutcome(peer, canAddArtisan = true))
        val reader = designerScanOutcome(peer, canAddArtisan = false)
        assertNull(reader.action)
        assertEquals(ScanCopy.FROM_PEER, reader.title)
        assertEquals("Only researchers and above can add artisans.", reader.detail)
        val other = ScanOutcome(ScanOutcomeKind.NOT_FOUND, ScanCopy.NOT_FOUND)
        assertSame(other, designerScanOutcome(other, canAddArtisan = false))
    }
}
