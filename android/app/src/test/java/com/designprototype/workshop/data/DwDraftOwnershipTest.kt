package com.designprototype.workshop.data

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DwDraftOwnershipTest {

    @Test
    fun `a draft another account captured is not sent under this account's token`() {
        assertTrue(dwDraftIsForAnotherAccount(ownerUserId = "designer-A", signedInUserId = "designer-B"))
    }

    @Test
    fun `the owner's own drafts go up as they always did`() {
        assertFalse(dwDraftIsForAnotherAccount(ownerUserId = "designer-A", signedInUserId = "designer-A"))
    }

    @Test
    fun `a draft that predates the stamp still syncs`() {
        assertFalse(dwDraftIsForAnotherAccount(ownerUserId = null, signedInUserId = "designer-B"))
    }
}
