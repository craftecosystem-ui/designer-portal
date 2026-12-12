package com.designprototype.workshop.data

import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class OfflineEverywhereTest {

    @Test
    fun a_background_pass_retries_only_for_work_a_connection_could_have_moved() {
        assertTrue(backgroundSyncShouldRetry(signedIn = true, waitingAfterPass = 3, online = true))
        assertFalse(backgroundSyncShouldRetry(signedIn = true, waitingAfterPass = 3, online = false))
        assertFalse(backgroundSyncShouldRetry(signedIn = true, waitingAfterPass = 0, online = true))
        assertFalse(backgroundSyncShouldRetry(signedIn = false, waitingAfterPass = 3, online = true))
    }

    private fun media(designWorkshopId: String? = null, location: LocationRequest? = null) = PendingMedia(
        localPath = "/data/outbox/media/a.jpg",
        originalFilename = "a.jpg",
        mimeType = "image/jpeg",
        mediaType = "IMAGE",
        caption = "Courtyard",
        designWorkshopId = designWorkshopId,
        location = location,
    )

    private fun complete(pm: PendingMedia, type: String, id: String) = pendingMediaCompleteRequest(
        pm = pm,
        filename = "a.jpg",
        linkedRecordType = type,
        linkedRecordId = id,
        objectKey = "media/u/a.jpg",
        bucket = null,
        publicUrl = null,
        sizeBytes = 10,
        recordedAt = "2026-10-16T08:00:00Z",
    )

    @Test
    fun a_queued_loose_upload_carries_its_workshop_and_fix_to_the_server() {
        val fix = LocationRequest(latitude = 23.25, longitude = 69.66)
        val request = complete(media(designWorkshopId = "dw1", location = fix), "artisan", "a1")
        assertEquals("dw1", request.designWorkshopId)
        assertEquals(fix, request.location)
    }

    @Test
    fun a_loose_upload_with_no_record_chosen_sends_no_link_as_the_online_path_does() {
        val request = complete(media(), "", "")
        assertNull(request.linkedRecordType)
        assertNull(request.linkedRecordId)
    }

    @Test
    fun an_accepted_measurement_keeps_its_marker_across_a_restored_draft() {
        val marker = buildJsonObject { put("method", JsonPrimitive("PHOTO_GEOMETRY")) }
        val before = DwMeasurementMarkers().apply { accept("lengthInches", "12.4", marker) }
        val draft = before.toDraft()

        val after = DwMeasurementMarkers().apply { restoreDraft(draft) }

        val body = after.body(mapOf("lengthInches" to "12.4"))!!
        assertEquals("PHOTO_GEOMETRY", body["lengthInches"]!!.jsonObject["method"]!!.jsonPrimitive.content)
        assertNull(after.body(mapOf("lengthInches" to "12.5")))
    }
}
