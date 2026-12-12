package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DwDesignerTeamTest {

    private val a = "cmsvdesigner00000000000a"
    private val b = "cmsvdesigner00000000000b"
    private val c = "cmsvdesigner00000000000c"

    @Test
    fun `an unticked lead is dropped and the first ticked is promoted`() {
        val resolved = dwNamedDesignerTeam(chosen = listOf(b, c), lead = a)
        assertEquals(b, resolved.lead)
        assertEquals(listOf(b, c), resolved.team)
        assertFalse("the removed designer must not come back", a in resolved.team)
    }

    private fun wire(body: DesignWorkshopCreateBody): String =
        ApiClient.json.encodeToString(DesignWorkshopCreateBody.serializer(), body)

    @Test
    fun `a one-designer create carries the singular key and not the plural one`() {
        val fields = dwDesignerCreateFields(chosen = listOf(a), lead = "")
        val json = wire(
            DesignWorkshopCreateBody(
                title = "Bagru block printing",
                designerUserId = fields.designerUserId,
                designerUserIds = fields.designerUserIds,
            )
        )
        assertTrue(json.contains("\"designerUserId\":\"$a\""))
        assertFalse("this is the key that 422s an older API", json.contains("designerUserIds"))
    }

    @Test
    fun `a team create carries both keys with the lead first`() {
        val fields = dwDesignerCreateFields(chosen = listOf(b, a), lead = a)
        val json = wire(
            DesignWorkshopCreateBody(
                title = "Bagru block printing",
                designerUserId = fields.designerUserId,
                designerUserIds = fields.designerUserIds,
            )
        )
        assertTrue(json.contains("\"designerUserId\":\"$a\""))
        assertTrue(json.contains("\"designerUserIds\":[\"$a\",\"$b\"]"))
    }

    @Test
    fun `a pick the current search no longer offers survives`() {
        val next = dwOrderedDesignerPicks(
            previous = emptyList(),
            picked = setOf(a, b),
            offered = listOf(b),
        )
        assertTrue(a in next && b in next)
        assertEquals(2, next.size)
    }

    @Test
    fun `a draft from before the multi-select decodes into a team of one`() {
        val store = Json { ignoreUnknownKeys = true; encodeDefaults = true }
        val old = """{"schemaVersion":2,"workshopId":"local-abc","title":"Bagru","designerUserId":"$a"}"""
        val draft = store.decodeFromString(WorkshopDraft.serializer(), old)

        assertEquals(a, draft.designerUserId)
        assertTrue("no rung was spent, so the key is simply absent", draft.designerUserIds.isEmpty())

        val resolved = dwNamedDesignerTeam(draft.designerUserIds, draft.designerUserId)
        assertEquals("the fortnight's designer is not lost", listOf(a), resolved.team)
        assertEquals(a, resolved.lead)
    }

    @Test
    fun `a courtyard draft remembers the whole team it was opened for`() {
        val store = Json { ignoreUnknownKeys = true; encodeDefaults = true }
        val before = WorkshopDraft(
            workshopId = "local-abc",
            title = "Bagru block printing",
            designerUserId = a,
            designerUserIds = listOf(a, b, c),
        )
        val after = store.decodeFromString(
            WorkshopDraft.serializer(),
            store.encodeToString(WorkshopDraft.serializer(), before)
        )
        assertEquals(listOf(a, b, c), after.designerUserIds)
        assertEquals(a, after.designerUserId)
    }
}
