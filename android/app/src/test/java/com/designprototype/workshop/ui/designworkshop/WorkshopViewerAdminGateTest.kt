package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.data.UserDto
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Test

class WorkshopViewerAdminGateTest {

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
    fun `administering viewers is require_admin exactly, for every role at once`() {
        val allowed = everyRole.filter { mayAdministerViewers(user(it)) }.toSet()

        assertEquals(
            "mayAdministerViewers must equal deps.is_admin — require_admin gates all three routes",
            setOf("ADMIN", "MASTER_ADMIN"),
            allowed
        )
    }

    @Test
    fun `nobody signed in is nobody`() {
        assertFalse(mayAdministerViewers(null))
    }

    @Test
    fun `an unknown role is refused rather than ranked into the set`() {
        assertFalse(mayAdministerViewers(user("SUPER_ADMIN")))
    }
}
