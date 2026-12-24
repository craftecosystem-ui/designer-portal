package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Test

class DwFieldProvenanceWireTest {

    private val json = Json { ignoreUnknownKeys = true; encodeDefaults = true }

    private val stageJson = """
        {
          "singleton": {"venue": "Barpali"},
          "collections": {
            "participant": [
              {"name": "Latha Devi", "phone": "9000011111", "_entryId": "ent_p1", "_ordinal": 0},
              {"name": "Kamla Bai", "_entryId": "ent_p2", "_ordinal": 1}
            ]
          },
          "custom": {"dyesrc": "Indigo"},
          "provenance": {
            "singleton": {
              "venue": {"by": "usr_asha", "byName": "Asha Patel",
                        "at": "2026-03-08T15:30:00+00:00", "source": "designer"}
            },
            "collections": {
              "participant": {
                "ent_p1": {
                  "name": {"by": "usr_meena", "byName": "Meena Iyer",
                           "at": "2026-03-01T09:00:00+00:00", "source": "reference",
                           "refModel": "Artisan", "refId": "art_1", "refKey": "name"},
                  "phone": {"by": "usr_asha", "byName": "Asha Patel",
                            "at": "2026-03-08T15:30:00+00:00", "source": "designer"}
                },
                "ent_p2": {
                  "name": {"by": "usr_gone", "byName": null,
                           "at": "2026-03-01T09:00:00+00:00", "source": "reference",
                           "refModel": "Artisan", "refId": "art_2", "refKey": "name"}
                }
              }
            },
            "custom": {
              "dyesrc": {"by": "usr_asha", "byName": "Asha Patel",
                         "at": "2026-03-08T15:30:00+00:00", "source": "designer"}
            }
          },
          "customSchemaVersion": "v1"
        }
    """.trimIndent()

    private fun bucket(): StageBucketDto =
        json.decodeFromString(StageBucketDto.serializer(), stageJson)

    @Test
    fun `rows are addressed by entry id so a re-sort cannot misalign them`() {
        val prov = bucket().provenance
        assertEquals("usr_meena", prov.forRow("participant", "ent_p1")["name"]!!.by)
        assertEquals("usr_gone", prov.forRow("participant", "ent_p2")["name"]!!.by)
        assertNull(prov.forRow("participant", "ent_p2")["phone"])
    }

    @Test
    fun `a row this device created offline has no stamps and does not crash asking`() {
        val prov = bucket().provenance
        assertEquals(emptyMap<String, DwFieldStampDto>(), prov.forRow("participant", null))
        assertEquals(emptyMap<String, DwFieldStampDto>(), prov.forRow("participant", ""))
        assertEquals(emptyMap<String, DwFieldStampDto>(), prov.forRow("prototype", "ent_p1"))
    }

    @Test
    fun `the phone never sends a stamp back`() {
        val body = json.encodeToString(
            StageSaveBody.serializer(),
            StageSaveBody(
                entries = listOf(
                    StageEntryBody(
                        entityKey = "participant",
                        data = kotlinx.serialization.json.JsonObject(emptyMap()),
                    )
                ),
                replaceCollections = false,
            )
        )
        assertFalse(body.contains("provenance"))
        assertFalse(body.contains("fieldProvenance"))
        assertFalse(body.contains("byName"))
    }
}
