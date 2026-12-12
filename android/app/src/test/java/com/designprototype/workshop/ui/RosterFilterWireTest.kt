package com.designprototype.workshop.ui

import com.designprototype.workshop.data.DesignerRosterDto
import com.designprototype.workshop.data.RosterPageDto
import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.time.LocalDate

class RosterFilterWireTest {

    private val json = Json {
        ignoreUnknownKeys = true
        explicitNulls = false
        isLenient = true
        coerceInputValues = true
    }

    private val today = LocalDate.of(2026, 8, 30)

    @Test
    fun `the default state of either screen sends no filter at all`() {
        RosterKind.entries.forEach { kind ->
            val query = rosterQueryParams(kind, emptyRosterFilters(kind), today)
            assertNull("$kind search", query.search)
            assertNull("$kind status", query.status)
            assertNull("$kind standing", query.standing)
            assertNull("$kind roles", query.roles)
            assertNull("$kind institutions", query.institutions)
            assertNull("$kind dateField", query.dateField)
            assertNull("$kind dateFrom", query.dateFrom)
            assertNull("$kind dateTo", query.dateTo)
            assertNull("$kind sort", query.sort)
            assertNull("$kind dir", query.dir)
            assertTrue("$kind must risk nothing", query.newGrammarKeys.isEmpty())
        }
    }

    @Test
    fun `a key that does not belong to a route is never sent to it`() {
        val loaded = RosterFilters(
            status = setOf("ACTIVE"),
            standing = "suspended",
            institutions = setOf("NID"),
        )
        val access = rosterQueryParams(RosterKind.ACCESS, loaded, today)
        val designer = rosterQueryParams(RosterKind.DESIGNER, loaded, today)

        assertNotNull("status belongs to the allow-list", access.status)
        assertNull("standing does not", access.standing)
        assertNull("institutions do not — AccessRoster has no such column", access.institutions)

        assertNull("status does not belong to the designer roster", designer.status)
        assertNotNull(designer.standing)
        assertNotNull(designer.institutions)
    }

    @Test
    fun `a roster row still decodes through the new envelope`() {
        val page = json.decodeFromString<RosterPageDto<DesignerRosterDto>>(
            """
            {"items":[{"id":"r1","email":"c.iyer@example.org"}],
             "total":1,"page":1,"pageSize":50,"pages":1,"roleMatchTruncated":false}
            """.trimIndent()
        )
        assertEquals(1, page.items.size)
        assertTrue("a row with no isActive must read as able to sign in", page.items[0].isActive)
        assertNull(page.items[0].fullName)
    }

    @Test
    fun `every filter the two screens offer reaches the wire`() {
        val access = rosterQueryParams(
            RosterKind.ACCESS,
            RosterFilters(
                search = "ravi",
                status = setOf("SUSPENDED"),
                roles = setOf("DESIGNER", ADMIT_ROLE_DEFAULT),
                dateField = "requested",
                range = RosterRange.LAST_7_DAYS,
                sort = "attempts",
                dir = RosterDir.DESC,
            ),
            today,
        )
        assertEquals("ravi", access.search)
        assertEquals("SUSPENDED", access.status)
        assertEquals("DESIGNER,default", access.roles)
        assertEquals("requested", access.dateField)
        assertNotNull(access.dateFrom)
        assertNotNull(access.dateTo)
        assertEquals("attempts", access.sort)
        assertEquals("desc", access.dir)

        val designer = rosterQueryParams(
            RosterKind.DESIGNER,
            RosterFilters(
                standing = "suspended",
                roles = setOf(ROLE_NEVER_SIGNED_IN, "ADMIN"),
                institutions = setOf("NIFT", INSTITUTION_NONE, "NID"),
                dateField = "revoked",
                range = RosterRange.CUSTOM,
                from = LocalDate.of(2026, 1, 1),
                sort = "institution",
                dir = RosterDir.ASC,
            ),
            today,
        )
        assertEquals("suspended", designer.standing)
        assertEquals("ADMIN,never-signed-in", designer.roles)
        assertEquals("NID,NIFT,none", designer.institutions)
        assertEquals("revoked", designer.dateField)
        assertNotNull("a range open at one end is still a range", designer.dateFrom)
        assertNull(designer.dateTo)
        assertEquals("institution", designer.sort)
        assertEquals("asc", designer.dir)
    }
}
