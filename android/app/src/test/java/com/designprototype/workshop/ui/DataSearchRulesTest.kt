package com.designprototype.workshop.ui

import com.designprototype.workshop.data.ApiClient
import com.designprototype.workshop.data.UnifiedSearchResponse
import kotlinx.serialization.json.JsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DataSearchRulesTest {
    private val body = """
        {"query": "indigo", "mode": "text", "suggestion": "indigo",
         "groups": [
           {"type": "transcripts", "label": "Transcripts", "total": 21, "localTotal": 21, "remoteTotal": 0,
            "items": [
              {"portal": "fieldRepository", "local": true, "type": "transcripts", "id": "m1", "title": "Section D",
               "snippet": "the mud resists the indigo", "highlights": [[20, 26], [400, 500]],
               "startMs": 724000, "mediaType": "AUDIO", "recordDate": "2026-09-22T10:00:00Z"}
            ]},
           {"type": "artisans", "label": "Artisans", "total": 1, "localTotal": 1, "remoteTotal": 0,
            "items": [
              {"portal": "fieldRepository", "local": true, "type": "artisans", "id": "a1", "title": "Giriraj",
               "alsoIn": {"portal": "designer", "id": "d1", "openUrl": "https://designer.example/artisans/d1", "subtitle": "31 files there"}}
            ]},
           {"type": "tools", "label": "Tools", "total": 2, "localTotal": 0, "remoteTotal": 2,
            "items": [
              {"portal": "designer", "local": false, "type": "tools", "id": "t9", "title": "Stirrer",
               "alsoIn": [{"portal": "designer", "id": "x"}]}
            ]}
         ],
         "remote": {"portal": "designer", "label": "Designer portal", "status": "ok"},
         "typesRefused": []}
    """.trimIndent()

    private fun parse(): UnifiedSearchResponse = ApiClient.json.decodeFromString(UnifiedSearchResponse.serializer(), body)

    @Test fun `the answer decodes with also-in as an object or a list`() {
        val r = parse()
        val artisan = r.groups[1].items.single()
        assertEquals("31 files there", (DataSearchRules.alsoIn(artisan)?.get("subtitle") as? JsonPrimitive)?.content)
        assertEquals("x", (DataSearchRules.alsoIn(r.groups[2].items.single())?.get("id") as? JsonPrimitive)?.content)
        assertNull(DataSearchRules.alsoIn(r.groups[0].items.single()))
        assertEquals("indigo", r.suggestion)
    }

    @Test fun `every result type the backend can return opens something`() {
        val located = setOf("workshop", "artisan", "craft", "product", "tool", "process", "interview", "media", "designWorkshop")
        for (type in com.designprototype.workshop.data.UNIFIED_SEARCH_TYPES) {
            val here = DataSearchRules.openOf(type, local = true)
            assertTrue("$type has no action here", here != null)
            if (here == DataSearchOpen.LOCATE) assertTrue("$type locates as an unknown kind", DataSearchRules.locateType(type) in located)
            assertEquals(DataSearchOpen.REMOTE, DataSearchRules.openOf(type, local = false))
        }
        assertEquals(DataSearchOpen.CLUSTER, DataSearchRules.openOf("clusters", local = true))
        assertNull(DataSearchRules.locateType("clusters"))
    }
}
