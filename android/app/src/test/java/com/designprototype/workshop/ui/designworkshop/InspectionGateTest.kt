package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.data.DwInspectionDestination
import com.designprototype.workshop.data.UserDto
import com.designprototype.workshop.data.canInspectDesignWorkshops
import com.designprototype.workshop.data.dwInspectionIsReadOnly
import com.designprototype.workshop.data.dwInspectionMayOpen
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class InspectionGateTest {

    private fun user(role: String) =
        UserDto(id = "u-$role", email = "$role@example.org", name = role, role = role)

    private val everyRole = listOf(
        "CROWDSOURCE_VOLUNTEER",
        "FIELD_CONTRIBUTOR",
        "RESEARCHER",
        "DESIGNER",
        "INSPECTOR",
        "PROFESSOR",
        "ASSISTANT_DIRECTOR",
        "REGIONAL_DIRECTOR",
        "MINISTRY_ADMIN",
        "ADMIN",
        "MASTER_ADMIN",
    )

    @Test
    fun `exactly one tier may read an inspection, and it is not the top of the ladder`() {
        val admitted = everyRole.filter { canInspectDesignWorkshops(it) }
        assertEquals(
            "the handset's read door is the Inspector / Reviewer tier — the server's INSPECTION_ROLES. " +
                "The server also admits the three administering tiers by appointment since 2026-10-09, " +
                "and this handset leaves that to the web (D5)",
            listOf("INSPECTOR"),
            admitted
        )
    }

    @Test
    fun `an unknown role is refused, so a server one tier ahead fails closed`() {
        assertFalse(canInspectDesignWorkshops("SUPERUSER"))
        assertFalse(canInspectDesignWorkshops(""))
        assertFalse(canInspectDesignWorkshops(null))
    }

    @Test
    fun `appointing an inspector is admin only`() {
        val admitted = everyRole.filter { mayAdministerInspections(user(it)) }
        assertEquals(
            "on this handset the appointment screen is deps.is_admin — the server's " +
                "require_workshop_assigner also admits a Ministry Admin, whose surfaces are web-only — " +
                "and never a designer, so that the inspected cannot choose the inspector",
            listOf("ADMIN", "MASTER_ADMIN"),
            admitted
        )
        assertFalse("a signed-out account administers nothing", mayAdministerInspections(null))
    }

    @Test
    fun `an absent readOnly means read-only, because the quiet side here is the dangerous one`() {
        assertTrue("absent must fail closed", dwInspectionIsReadOnly(null))
        assertTrue(dwInspectionIsReadOnly(true))
        assertFalse(dwInspectionIsReadOnly(false))
    }

    @Test
    fun `every design-workshop destination is refused on a read, and admitted when it is not one`() {
        DwInspectionDestination.entries.forEach {
            assertFalse("$it was offered on a read", dwInspectionMayOpen(it, true))
            assertFalse("$it was offered on a payload with no flag", dwInspectionMayOpen(it, null))
        }
        DwInspectionDestination.entries.forEach {
            assertTrue("$it must be reachable once readOnly is explicitly false", dwInspectionMayOpen(it, false))
        }
        assertEquals(
            "the nine routes a workshop offers a designer, mirroring DESIGN_WORKSHOP_DESTINATIONS " +
                "in frontend/lib/designWorkshopInspections.ts",
            9,
            DwInspectionDestination.entries.size
        )
    }
}
