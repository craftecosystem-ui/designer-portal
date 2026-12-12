package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Test

class DwDeviceTierTest {

    private val mib: Long = 1024L * 1024L

    private val fourGigClassPhone = DwDeviceMeasurement(
        totalRamBytes = 3_700L * mib,
        availableRamBytes = 1_100L * mib,
        lowRamDevice = false,
        freeStorageBytes = 12_000L * mib,
        abis = listOf("arm64-v8a", "armeabi-v7a"),
        thermal = DwThermalState.NONE,
        charging = false,
    )

    private val NOT_A_REAL_MODEL = DwModelPlan(
        modelId = "not-a-real-model-invented-for-this-test",
        quantisation = "int4",
        abi = "arm64-v8a",
        languages = listOf("or-IN", "as-IN"),
        contextCapTokens = 2048,
        runBound = "one generation at the invented 2,048-token context cap above",
        onDiskBytes = 900L * mib,
        peakRssBytes = 1_200L * mib,
        measuredOn = "no handset — this plan is a test fixture",
        survivesBackgrounding = true,
    )

    @Test
    fun `a model is refused storage it would fill to the brim`() {
        val tight = fourGigClassPhone.copy(
            totalRamBytes = 5_700L * mib,
            availableRamBytes = 2_000L * mib,
            freeStorageBytes = 1_500L * mib,
        )
        assertEquals(DwTierRefusal.NOT_ENOUGH_FREE_STORAGE, dwPlanFits(NOT_A_REAL_MODEL, tight))
    }

    @Test
    fun `a model that failed to load on this handset is not offered again`() {
        val roomy = fourGigClassPhone.copy(
            totalRamBytes = 11_800L * mib,
            availableRamBytes = 4_000L * mib,
            freeStorageBytes = 20_000L * mib,
        )
        val note = DwLoadFailureNote(
            tier = DwAiTier.TIER_2,
            modelId = NOT_A_REAL_MODEL.modelId,
            contextCapTokens = NOT_A_REAL_MODEL.contextCapTokens,
            detail = "the runtime returned an out-of-memory error while mapping the weights",
        )
        assertEquals(
            DwTierOffer.None(DwTierRefusal.LOAD_FAILED_HERE_BEFORE),
            dwBestPlan(listOf(NOT_A_REAL_MODEL), roomy, listOf(note))
        )
    }

    @Test
    fun `Tier 2 never starts while capture is open, whatever else is true`() {
        val perfect = DwTierOffer.Available(NOT_A_REAL_MODEL, headroomBytes = 4_000L * mib)
        assertEquals(
            DwTier2Window.WAIT_CAPTURE_IS_OPEN,
            dwTier2RunWindow(perfect, capturing = true, thermal = DwThermalState.NONE)
        )
        assertEquals(
            DwTier2Window.RUN_NOW,
            dwTier2RunWindow(perfect, capturing = false, thermal = DwThermalState.NONE)
        )
    }
}
