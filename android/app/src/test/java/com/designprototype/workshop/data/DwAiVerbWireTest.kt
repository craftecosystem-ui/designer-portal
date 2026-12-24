package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import org.junit.Assert.assertEquals
import org.junit.Test

class DwAiVerbWireTest {

    private val json = Json {
        ignoreUnknownKeys = true
        explicitNulls = false
        isLenient = true
        coerceInputValues = true
    }

    private val LIVE_VERB_201 = """
        {
          "layer": {
            "id": "lyr_01",
            "designWorkshopId": "dw_77",
            "kind": "PROOFREAD",
            "tier": "TIER_3",
            "source": {
              "kind": "SUPPLIED_TEXT",
              "id": null,
              "text": "The dabu block is cut from teak."
            },
            "provider": "openai",
            "modelId": "gpt-6-luna",
            "modelVersion": null,
            "language": "English",
            "sourceLanguage": null,
            "targetLanguage": null,
            "producedAt": "2026-08-19T10:30:00+00:00",
            "createdAt": "2026-08-19T10:30:05+00:00",
            "createdById": "usr_meera",
            "accepted": false,
            "acceptedAt": null,
            "acceptedById": null,
            "textChars": 32,
            "preview": "The dabu block is cut from teak.",
            "payload": null,
            "textWithheld": false,
            "deletedAt": null,
            "text": "The dabu block is cut from teak."
          },
          "accepted": false,
          "acceptanceRequired": true,
          "aiVerbsLimit": 25,
          "aiVerbsUsed": 22,
          "aiVerbsRemaining": 3,
          "aiVerbDay": "2026-08-19",
          "aiVerbsByVerb": {
            "PROOFREAD": 12,
            "CAPTION": 10
          }
        }
    """.trimIndent()

    @Test
    fun `the layer on a 201 decodes into every field a reviewer opens the screen for`() {
        val result = json.decodeFromString(DwAiVerbResultDto.serializer(), LIVE_VERB_201)
        val layer = result.layer

        assertEquals("lyr_01", layer.id)
        assertEquals("dw_77", layer.designWorkshopId)
        assertEquals("PROOFREAD", layer.kind)
        assertEquals("TIER_3", layer.tier)
        assertEquals("openai", layer.provider)
        assertEquals("gpt-6-luna", layer.modelId)
        assertEquals("English", layer.language)
        assertEquals("usr_meera", layer.createdById)
        assertEquals("The dabu block is cut from teak.", layer.text)
        assertEquals(32, layer.textChars)
        assertEquals("The dabu block is cut from teak.", layer.preview)
    }

    @Test
    fun `the allowance rides on the 201 under the server's own five key names`() {
        val result = json.decodeFromString(DwAiVerbResultDto.serializer(), LIVE_VERB_201)
        assertEquals(25, result.aiVerbsLimit)
        assertEquals(22, result.aiVerbsUsed)
        assertEquals(3, result.aiVerbsRemaining)
        assertEquals("2026-08-19", result.aiVerbDay)
        assertEquals(mapOf("PROOFREAD" to 12, "CAPTION" to 10), result.aiVerbsByVerb)
    }

    private fun keysOf(encoded: String): Set<String> =
        (json.parseToJsonElement(encoded) as JsonObject).keys

    @Test
    fun `a proofread over a passage sends text and never a layer id`() {
        val body = dwProofreadBody(DwVerbSource.Passage("teh block"), language = "English")
        val keys = keysOf(json.encodeToString(DwProofreadBody.serializer(), body))
        assertEquals(setOf("text", "language"), keys)
    }

    @Test
    fun `a proofread over a stored layer sends the layer id and never text`() {
        val body = dwProofreadBody(DwVerbSource.StoredLayer("lyr_09"))
        val keys = keysOf(json.encodeToString(DwProofreadBody.serializer(), body))
        assertEquals(setOf("sourceLayerId"), keys)
    }
}
