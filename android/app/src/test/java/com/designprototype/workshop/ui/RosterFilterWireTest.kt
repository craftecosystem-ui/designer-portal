package com.designprototype.workshop.ui

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Test
import java.time.LocalDate

class RosterFilterWireTest {

    private val today = LocalDate.of(2026, 8, 30)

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
