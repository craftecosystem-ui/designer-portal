package com.designprototype.workshop.ui

import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.test.assertCountEquals
import androidx.compose.ui.test.hasSetTextAction
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.v2.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performTextInput
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.designprototype.workshop.MultiNoteInput
import com.designprototype.workshop.data.FormDraftStore
import com.designprototype.workshop.data.TokenStore
import org.junit.After
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

private const val FORM = "artisan:late-note-test"

private const val SPOKEN = "a minute of speech"

@RunWith(AndroidJUnit4::class)
class LateNoteUiTest {
    @get:Rule
    val compose = createComposeRule()

    private val context = InstrumentationRegistry.getInstrumentation().targetContext.applicationContext
    private val owner = TokenStore(context).getUser()?.id

    @After
    fun forgetTheDraft() = FormDraftStore.clear(context, owner, FORM)

    private fun keptNote(): String = FormDraftStore.load(context, owner, FORM)?.fields?.get("notes").orEmpty()

    private fun field(text: String) = compose.onAllNodes(hasSetTextAction() and hasText(text, substring = true))

    private fun waitForField(text: String) = compose.waitUntil(10_000) { field(text).fetchSemanticsNodes().isNotEmpty() }

    @Composable
    private fun Form() {
        var notes by remember { mutableStateOf("") }
        val _ = rememberFormDraft(
            key = FORM,
            snapshot = { mapOf("notes" to notes) },
            restore = { notes = it["notes"] ?: notes },
        )
        MultiNoteInput(value = notes, dictate = false) { notes = it }
    }

    @Test
    fun aRestoredDraftShowsItsNoteAndTypingAddsToIt() {
        FormDraftStore.save(context, owner, FORM, mapOf("notes" to SPOKEN))
        var open by mutableStateOf(true)
        compose.setContent { DesignWorkshopTheme(darkTheme = false) { if (open) Form() } }
        waitForField(SPOKEN)
        field(SPOKEN)[0].performTextInput("typed later ")
        compose.waitUntil(10_000) { "typed later" in keptNote() }
        assertTrue("Typing erased the restored note: ${keptNote()}", SPOKEN in keptNote())
        open = false
        compose.waitForIdle()
        open = true
        waitForField("typed later")
        waitForField(SPOKEN)
    }

    @Test
    fun aRecordsNoteThatComesLateIsKeptWhenOneTypes() {
        var stored by mutableStateOf("")
        compose.setContent {
            DesignWorkshopTheme(darkTheme = false) {
                MultiNoteInput(value = stored, resetKey = "the same step", dictate = false) { stored = it }
            }
        }
        compose.waitForIdle()
        stored = SPOKEN
        waitForField(SPOKEN)
        compose.onNodeWithText("Add note").performClick()
        compose.onAllNodes(hasSetTextAction()).assertCountEquals(2)
        compose.onAllNodes(hasSetTextAction())[1].performTextInput("typed later")
        compose.waitForIdle()
        assertTrue("The late note was lost: $stored", stored == "$SPOKEN\n\ntyped later")
    }
}
