package com.designprototype.workshop.ui

import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Star
import com.designprototype.workshop.data.UserDto
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class AppSearchTest {

    private fun item(group: AppSearchGroup, key: String, title: String, keywords: List<String> = emptyList()) =
        AppSearchItem(group, key, title, Icons.Filled.Star, keywords = keywords) {}

    @Test
    fun `within a group better matches rise and ties keep their arrival order`() {
        val sections = groupAppSearchResults(
            listOf(
                item(AppSearchGroup.ARTISANS, "1", "Old Kota weaver"),
                item(AppSearchGroup.ARTISANS, "2", "Kotak"),
                item(AppSearchGroup.ARTISANS, "3", "Kota"),
                item(AppSearchGroup.ARTISANS, "4", "Mukota"),
                item(AppSearchGroup.ARTISANS, "5", "Kotah")
            ),
            "kota"
        )
        assertEquals(listOf("3", "2", "5", "1", "4"), sections.single().items.map { it.key })
    }

    private fun user(role: String) = UserDto(id = "u-$role", email = "$role@example.org", name = role, role = role)

    private val everyRole = listOf(
        "CROWDSOURCE_VOLUNTEER", "FIELD_CONTRIBUTOR", "RESEARCHER", "DESIGNER", "INSPECTOR",
        "PROFESSOR", "ASSISTANT_DIRECTOR", "REGIONAL_DIRECTOR", "MINISTRY_ADMIN", "ADMIN", "MASTER_ADMIN"
    )

    @Test
    fun `the screens a search offers are exactly the menu this role sees`() {
        everyRole.forEach { role ->
            listOf(true, false).forEach { adminMode ->
                val visible = visibleNavItems(user(role), adminMode)
                val screens = appSearchScreenItems(visible) {}
                assertEquals("$role/$adminMode", visible.map { it.label }, screens.map { it.title })
                assertTrue(screens.all { it.group == AppSearchGroup.SCREENS })
            }
        }
        val volunteer = appSearchScreenItems(visibleNavItems(user("CROWDSOURCE_VOLUNTEER"), false)) {}
        assertFalse("a volunteer is never offered admin screens", volunteer.any { it.title == "Manage users" })
    }
}
