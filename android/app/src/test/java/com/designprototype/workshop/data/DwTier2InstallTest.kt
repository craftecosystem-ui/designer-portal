package com.designprototype.workshop.data

import java.io.File
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DwTier2InstallTest {

    private val e2b get() = DW_TIER2_PLANS.first { it.modelId == "gemma-4-E2B-it.litertlm" }
    private val e4b get() = DW_TIER2_PLANS.first { it.modelId == "gemma-4-E4B-it.litertlm" }

    @Test
    fun `a verb runs on the smallest verified model, never one that failed to load here`() {
        assertNull(dwTier2ModelToRun(emptySet(), emptyList()))
        assertEquals(e4b, dwTier2ModelToRun(setOf(e4b.modelId), emptyList()))
        assertEquals(e2b, dwTier2ModelToRun(setOf(e2b.modelId, e4b.modelId), emptyList()))
        val failed = DwLoadFailureNote(DwAiTier.TIER_2, e2b.modelId, e2b.contextCapTokens, "OOM")
        assertEquals(
            "a failure is data: the model that would not load here is not tried again",
            e4b,
            dwTier2ModelToRun(setOf(e2b.modelId, e4b.modelId), listOf(failed))
        )
        assertNull(dwTier2ModelToRun(setOf(e2b.modelId), listOf(failed)))
        assertNull(dwTier2ModelToRun(setOf(e2b.modelId), emptyList(), runtimePresent = false))
        val tier1Failure = failed.copy(tier = DwAiTier.TIER_1)
        assertEquals("a Tier 1 failure says nothing about a Tier 2 model", e2b, dwTier2ModelToRun(setOf(e2b.modelId), listOf(tier1Failure)))
    }

    @Test
    fun `the run window is the design's own — never beside capture, never on a hot phone`() {
        val model = e2b
        assertNull(dwTier2RunRefusal(DwTier2Verb.PROOFREAD, 200, model, false, DwThermalState.NONE))
        assertNull(dwTier2RunRefusal(DwTier2Verb.TRANSLATION, 200, model, false, DwThermalState.UNMEASURED))
        assertEquals(DwTier2RunRefusal.NOT_NOW, dwTier2RunRefusal(DwTier2Verb.PROOFREAD, 200, model, true, DwThermalState.NONE))
        assertEquals(DwTier2RunRefusal.NOT_NOW, dwTier2RunRefusal(DwTier2Verb.PROOFREAD, 200, model, false, DwThermalState.SEVERE))
        assertEquals(DwTier2RunRefusal.NO_MODEL, dwTier2RunRefusal(DwTier2Verb.PROOFREAD, 200, null, false, DwThermalState.NONE))
        assertEquals(
            "a passage beyond the measured envelope takes the cloud path",
            DwTier2RunRefusal.PASSAGE_TOO_LONG,
            dwTier2RunRefusal(DwTier2Verb.PROOFREAD, DW_TIER2_MAX_PASSAGE_CHARS + 1, model, false, DwThermalState.NONE)
        )
        assertEquals(
            "expansion is the design's last verb and stays in the cloud",
            DwTier2RunRefusal.VERB_NOT_ON_DEVICE,
            dwTier2RunRefusal(DwTier2Verb.EXPANDED, 200, model, false, DwThermalState.NONE)
        )
        assertEquals(setOf(DwTier2Verb.PROOFREAD, DwTier2Verb.TRANSLATION), DW_TIER2_ON_DEVICE_VERBS)
    }
}
