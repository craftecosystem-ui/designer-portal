package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class DwDetachDeletesOneFileTest {

    private fun media(id: String, path: String) = DraftMedia(id = id, relativePath = path)

    @Test
    fun `the file of the descriptor that was removed is the one deleted`() {
        val target = WorkshopDraftStore.detachedFileToDelete(
            removedPath = "media/aaa.jpg",
            survivors = listOf(media("m2", "media/bbb.jpg"), media("m3", "media/ccc.jpg")),
        )
        assertEquals("media/aaa.jpg", target)
    }

    @Test
    fun `a blank relative path is never turned into a deletion`() {
        assertNull(WorkshopDraftStore.detachedFileToDelete("", emptyList()))
        assertNull(WorkshopDraftStore.detachedFileToDelete("   ".trim(), emptyList()))
    }

    @Test
    fun `bytes a surviving descriptor still names are kept`() {
        assertNull(
            WorkshopDraftStore.detachedFileToDelete(
                removedPath = "media/aaa.jpg",
                survivors = listOf(media("m9", "media/aaa.jpg")),
            ),
        )
    }
}
