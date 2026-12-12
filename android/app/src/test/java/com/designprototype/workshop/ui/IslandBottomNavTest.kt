package com.designprototype.workshop.ui

import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Star
import com.designprototype.workshop.data.UserDto
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class IslandBottomNavTest {

    private val everyRole = listOf(
        "CROWDSOURCE_VOLUNTEER", "FIELD_CONTRIBUTOR", "RESEARCHER", "DESIGNER", "INSPECTOR",
        "PROFESSOR", "ASSISTANT_DIRECTOR", "REGIONAL_DIRECTOR", "MINISTRY_ADMIN", "ADMIN", "MASTER_ADMIN"
    )

    private fun entry(label: String) = IslandEntry(label, Icons.Filled.Star) {}

    private fun user(role: String) = UserDto(id = "u-$role", email = "$role@example.org", name = role, role = role)

    private fun slotsFor(role: String, adminMode: Boolean): List<IslandSlot> {
        val items = visibleNavItems(user(role), adminMode)
        val rootEntries = items.filter { it.group == null }.map { entry(it.label) }
        val groupEntries = NavGroup.entries.map { group ->
            IslandGroup(group.label, items.filter { it.group == group }.map { entry(it.label) })
        }
        return islandSlots(rootEntries, groupEntries)
    }

    @Test
    fun `role filtering decides what is behind More, never the other way round`() {
        everyRole.forEach { role ->
            listOf(true, false).forEach { adminMode ->
                val slots = slotsFor(role, adminMode)
                val split = splitIsland(slots)
                assertEquals("$role/$adminMode", slots.map { it.label }, (split.shown + split.overflow).map { it.label })
                assertTrue("$role/$adminMode draws at most five", split.shown.size + (if (split.hasMore) 1 else 0) <= ISLAND_MAX_VISIBLE)
                val behindMore = split.overflow.flatMap { slot ->
                    when (slot) {
                        is IslandSlot.Root -> listOf(slot.label)
                        is IslandSlot.Group -> slot.group.entries.map { it.label }
                    }
                }
                val visibleLabels = visibleNavItems(user(role), adminMode).map { it.label }.toSet()
                assertTrue("$role/$adminMode", visibleLabels.containsAll(behindMore))
            }
        }
    }
}
