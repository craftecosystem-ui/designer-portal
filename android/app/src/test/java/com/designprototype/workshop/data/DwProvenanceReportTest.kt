package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DwProvenanceReportTest {

    private val json = Json {
        ignoreUnknownKeys = true
        explicitNulls = false
        isLenient = true
        coerceInputValues = true
    }

    private val wire = """
        {
          "entries": [
            {
              "entryId": "ent_p1",
              "stageKey": "WORKSHOP_PLAN_PARTICIPANTS_OPENING",
              "entityKey": "participant",
              "ordinal": 0,
              "createdById": "usr_asha",
              "fields": {
                "name": {"by": "usr_meena", "byName": "Meena Iyer",
                         "at": "2026-03-01T09:00:00+00:00", "source": "reference",
                         "refModel": "Artisan", "refId": "art_1", "refKey": "name"},
                "village": {"by": "usr_meena", "byName": "Meena Iyer",
                            "at": "2026-03-01T09:00:00+00:00", "source": "reference",
                            "refModel": "Artisan", "refId": "art_1", "refKey": "village"},
                "phone": {"by": "usr_asha", "byName": "Asha Patel",
                          "at": "2026-03-08T15:30:00+00:00", "source": "designer"}
              },
              "canonical": {
                "name": {"stored": "Latha Devi", "canonical": "Latha Devi",
                         "diverged": false, "recordDeleted": false},
                "village": {"stored": "Barpali", "canonical": "Bargarh Town",
                            "diverged": true, "recordDeleted": false}
              }
            },
            {
              "entryId": "ent_p2",
              "stageKey": "WORKSHOP_PLAN_PARTICIPANTS_OPENING",
              "entityKey": "participant",
              "ordinal": 1,
              "createdById": "usr_asha",
              "fields": {
                "name": {"by": "usr_gone", "byName": null,
                         "at": "2026-03-01T09:00:00+00:00", "source": "reference",
                         "refModel": "Artisan", "refId": "art_2", "refKey": "name"}
              },
              "canonical": {
                "name": {"stored": "Kamla Bai", "canonical": null,
                         "diverged": false, "recordDeleted": true}
              }
            },
            {
              "entryId": "ent_s1",
              "stageKey": "WORKSHOP_SETUP",
              "entityKey": "workshopSetup",
              "ordinal": 0,
              "createdById": "usr_asha",
              "fields": {},
              "canonical": {}
            }
          ]
        }
    """.trimIndent()

    private fun decoded(): DwProvenanceReportDto =
        json.decodeFromString(DwProvenanceReportDto.serializer(), wire)

    @Test
    fun `the real response shape decodes, keys and all`() {
        val report = decoded()
        assertEquals(3, report.entries.size)

        val p1 = report.entries[0]
        assertEquals("ent_p1", p1.entryId)
        assertEquals("WORKSHOP_PLAN_PARTICIPANTS_OPENING", p1.stageKey)
        assertEquals("participant", p1.entityKey)
        assertEquals(0, p1.ordinal)
        assertEquals("usr_asha", p1.createdById)

        assertEquals(
            "From the artisan record, by Meena Iyer",
            p1.fields["village"]?.attribution()
        )
        assertTrue(p1.fields.containsKey("phone"))
        assertFalse(p1.canonical.containsKey("phone"))

        val village = p1.canonical["village"]!!
        assertEquals(JsonPrimitive("Barpali"), village.stored)
        assertEquals(JsonPrimitive("Bargarh Town"), village.canonical)
        assertTrue(village.diverged)
        assertFalse(village.recordDeleted)
    }

    @Test
    fun `an entry that copied nothing has an empty map and not a null`() {
        val singleton = decoded().entries[2]
        assertEquals(emptyMap<String, DwCanonicalComparisonDto>(), singleton.canonical)
        assertEquals(0, singleton.ordinal)
    }

    @Test
    fun `the deleted row survives decoding of the real payload, not only a hand-built one`() {
        val report = decoded()
        val deleted = report.entries[1].canonical["name"]!!
        assertTrue(deleted.recordDeleted)
        assertFalse("the server reports a deleted record as NOT diverged", deleted.diverged)
        assertTrue(deleted.hasMoved)
        assertEquals(DwDivergenceTally(records = 2, fields = 2), dwDivergenceTally(report))
    }
}
