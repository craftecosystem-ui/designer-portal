package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class DwAsrModelOfferTest {

    private val fleetHandset = DwDeviceMeasurement(
        totalRamBytes = 5_789_032L * 1024L,
        availableRamBytes = 1_285_164L * 1024L,
        lowRamDevice = false,
        freeStorageBytes = 39_034_012L * 1024L,
        abis = listOf("arm64-v8a", "armeabi-v7a", "armeabi"),
    )

    private val pinned = DW_ASR_MODELS.single()
    private val container = DW_ASR_MODEL_ARTIFACTS.single()

    private fun offer(
        state: DwAsrModelState = DwAsrModelState.NOT_INSTALLED,
        connection: DwConnection = DwConnection.UNMETERED,
        staged: Boolean = false,
        endpoint: DwAsrEndpointState = DwAsrEndpointState.UNKNOWN,
        measurement: DwDeviceMeasurement = fleetHandset,
    ): DwAsrModelOffer = dwAsrModelOffer(
        status = DwAsrModelStatus(state, if (state == DwAsrModelState.UNKNOWN) null else pinned),
        measurement = measurement,
        connection = connection,
        stagedFilesPresent = staged,
        catalogue = DW_ASR_MODELS,
        artifacts = DW_ASR_MODEL_ARTIFACTS,
        endpoint = endpoint,
    )

    @Test
    fun `staged files beat the endpoint, whatever the deployment says`() {
        DwAsrEndpointState.values().forEach { state ->
            assertEquals(
                "a phone with the files already on it was offered a fetch, on endpoint=$state",
                DwAsrModelOffer.INSTALL_FROM_STAGED_FILES,
                offer(staged = true, endpoint = state),
            )
        }
    }

    @Test
    fun `the endpoint route ignores the container's unreadability`() {
        assertFalse(
            "this test is meaningless if the pinned container became readable",
            container.container.readableInThisBuild,
        )
        assertEquals(
            DwAsrModelOffer.DOWNLOAD,
            offer(endpoint = DwAsrEndpointState.PUBLISHES),
        )
        assertTrue(dwAsrModelMayInstall(offer(endpoint = DwAsrEndpointState.PUBLISHES)))
    }

    @Test
    fun `an unknown endpoint state is not a published one, and is not a refusal either`() {
        assertEquals(
            DwAsrModelOffer.CONTAINER_NOT_READABLE_IN_THIS_BUILD,
            offer(endpoint = DwAsrEndpointState.UNKNOWN),
        )
        assertNotEquals(DwAsrModelOffer.DOWNLOAD, offer(endpoint = DwAsrEndpointState.UNKNOWN))
        assertFalse(dwAsrModelMayInstall(offer(endpoint = DwAsrEndpointState.UNKNOWN)))
    }

    @Test
    fun `the endpoint route is sized against the model alone, not the model plus a container`() {
        val room = dwAsrModelStorageNeededBytes(pinned) + 1L
        assertTrue(
            "the fixture must not fit the container route, or it proves nothing",
            room < dwAsrModelStorageNeededBytes(pinned, container),
        )
        val tight = fleetHandset.copy(freeStorageBytes = room)
        assertEquals(
            DwAsrModelOffer.DOWNLOAD,
            offer(endpoint = DwAsrEndpointState.PUBLISHES, measurement = tight),
        )
        val tooTight = fleetHandset.copy(freeStorageBytes = dwAsrModelStorageNeededBytes(pinned) - 1L)
        assertEquals(
            DwAsrModelOffer.NOT_ENOUGH_STORAGE,
            offer(endpoint = DwAsrEndpointState.PUBLISHES, measurement = tooTight),
        )
        assertEquals(
            DwAsrModelOffer.NOT_ENOUGH_STORAGE,
            offer(staged = true, measurement = tooTight),
        )
    }
}
