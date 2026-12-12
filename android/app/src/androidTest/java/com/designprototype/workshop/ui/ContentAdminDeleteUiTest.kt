package com.designprototype.workshop.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.v2.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.designprototype.workshop.data.EntryCommentDto
import com.designprototype.workshop.data.UserDto
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class ContentAdminDeleteUiTest {
    @get:Rule
    val compose = createComposeRule()

    private fun user(id: String, role: String) = UserDto(id = id, email = "$id@example.org", name = id, role = role)

    private fun showDangerZone(viewer: UserDto, adminView: Boolean, delete: () -> Unit = {}, deleted: () -> Unit = {}) {
        compose.setContent {
            MaterialTheme {
                if (RecordDangerZone.visible(viewer)) {
                    RecordDangerZoneCard(noun = "artisan", delete = { delete() }, onDeleted = deleted, onError = {})
                }
            }
        }
    }

    @Test
    fun aMinistryAdminSeesTheDangerZoneAndDeletesOnlyAfterConfirming() {
        var calls = 0
        var done = 0
        showDangerZone(user("ma", "MINISTRY_ADMIN"), adminView = true, delete = { calls++ }, deleted = { done++ })
        compose.onNodeWithText("Danger zone").assertIsDisplayed()
        compose.onNodeWithText("Delete this artisan").assertIsDisplayed().performClick()
        compose.onNodeWithText("Delete artisan?").assertIsDisplayed()
        assertEquals("nothing is deleted before the confirmation", 0, calls)
        compose.onNodeWithText("Delete").performClick()
        compose.waitForIdle()
        assertEquals(1, calls)
        assertEquals(1, done)
    }
}
