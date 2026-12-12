package com.designprototype.workshop.data

import java.io.File
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DwTier2LayerTest {

    private val provenance = DwTier2Provenance(
        provider = "on-device (LiteRT-LM)",
        modelId = "gemma-4-E2B-it.litertlm",
        modelVersion = "litertlm-android 0.16.0",
        language = "hi-IN",
        producedAtIso = "2026-08-13T03:10:00+05:30",
    )

    private val draft = DwTier2Draft(
        verb = DwTier2Verb.PROOFREAD,
        source = DwTier2Source.Layer("layer_abc"),
        text = "The warp was set on a pit loom.",
        provenance = provenance,
    )

    @Test
    fun `the body carries the provenance and lets the route fix the tier`() {
        val body = dwTier2LayerBody(draft)
        assertEquals("PROOFREAD", body["kind"])
        assertEquals("The warp was set on a pit loom.", body["text"])
        assertEquals("on-device (LiteRT-LM)", body["provider"])
        assertEquals("gemma-4-E2B-it.litertlm", body["modelId"])
        assertEquals("litertlm-android 0.16.0", body["modelVersion"])
        assertEquals("hi-IN", body["language"])
        assertEquals("2026-08-13T03:10:00+05:30", body["producedAt"])
        assertEquals("layer_abc", body["sourceLayerId"])

        assertFalse(body.keys.any { it.equals("tier", ignoreCase = true) })
        assertEquals("but the tier of an on-device run is not in doubt", "TIER_2", DW_TIER2_TIER)
    }

    @Test
    fun `one source, and the shape of it decides which key travels`() {
        assertEquals(
            "media_1",
            dwTier2LayerBody(
                draft.copy(verb = DwTier2Verb.CAPTION, source = DwTier2Source.Media("media_1"))
            )["sourceMediaId"]
        )
        val supplied = dwTier2LayerBody(
            draft.copy(verb = DwTier2Verb.EXPANDED, source = DwTier2Source.SuppliedText("terse note"))
        )
        assertEquals("terse note", supplied["sourceText"])
        assertFalse(
            "suppliedText is not a name anything in this system uses on the wire",
            supplied.keys.any { it.equals("suppliedText", ignoreCase = true) }
        )
        listOf(supplied, dwTier2LayerBody(draft)).forEach { body ->
            assertEquals(
                1,
                body.keys.count { it in setOf("sourceLayerId", "sourceMediaId", "sourceText") }
            )
        }
        assertEquals("the model's own words", "The warp was set on a pit loom.", supplied["text"])
        assertEquals("and the words it was given", "terse note", supplied["sourceText"])
    }

    @Test
    fun `a supplied-text run sends exactly the keys AiOnDeviceLayerIn declares`() {
        val body = dwTier2LayerBody(
            draft.copy(
                source = DwTier2Source.SuppliedText("the dabu paist"),
                provenance = provenance.copy(provider = DW_TIER2_PROVIDER, modelVersion = DW_TIER2_RUNTIME_VERSION),
            )
        )
        assertEquals(
            setOf("kind", "text", "provider", "modelId", "modelVersion", "language", "producedAt", "sourceText"),
            body.keys
        )
        assertEquals("litert-lm", body["provider"])
    }
}
