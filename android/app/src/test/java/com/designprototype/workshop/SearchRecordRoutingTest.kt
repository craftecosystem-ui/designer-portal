package com.designprototype.workshop

import com.designprototype.workshop.data.UserDto
import com.designprototype.workshop.ui.FIELD_NAV_ITEMS
import com.designprototype.workshop.ui.FieldPermissions
import com.designprototype.workshop.ui.NavDestination
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class SearchRecordRoutingTest {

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
    fun `the route is offered to exactly the roles the server lets open a workshop`() {
        val offered = everyRole.filter { SearchDesignWorkshopRoute.offeredTo(user(it)) }.toSet()
        assertEquals(
            "a tap onto a design workshop must equal deps.DESIGN_WORKSHOP_ROLES exactly",
            setOf(
                "DESIGNER",
                "MINISTRY_ADMIN", "REGIONAL_DIRECTOR", "ASSISTANT_DIRECTOR",
                "ADMIN", "MASTER_ADMIN"
            ),
            offered
        )
    }

    @Test
    fun `the search route, the menu row and the dashboard card never disagree`() {
        val row = FIELD_NAV_ITEMS.first { it.destination == NavDestination.DESIGN_WORKSHOPS }
        val disagreements = everyRole.filter { role ->
            val account = user(role)
            val fromSearch = SearchDesignWorkshopRoute.offeredTo(account)
            fromSearch != row.can(account) || fromSearch != DesignWorkshopCard.visibleTo(account)
        }
        assertEquals(
            "the search route, the Design workshops menu row and the dashboard card must agree",
            emptyList<String>(),
            disagreements
        )
    }

    @Test
    fun `a professor may search design workshops and may not open one, which is the whole gate`() {
        val professor = user("PROFESSOR")
        assertTrue(
            "a professor must keep the search chip",
            FieldPermissions.canViewDesignWorkshopData(professor)
        )
        assertFalse(
            "a professor must not be handed a tappable design-workshop row",
            SearchDesignWorkshopRoute.offeredTo(professor)
        )
        val designer = user("DESIGNER")
        assertTrue(SearchDesignWorkshopRoute.offeredTo(designer))
        assertFalse(FieldPermissions.canViewDesignWorkshopData(designer))
    }
}
