package com.designprototype.workshop.ui

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.test.assertCountEquals
import androidx.compose.ui.test.hasSetTextAction
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.v2.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performTextInput
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.designprototype.workshop.ArtisanForm
import com.designprototype.workshop.MultiNoteInput
import com.designprototype.workshop.data.ApiClient
import com.designprototype.workshop.data.ArtisanDetailDto
import com.designprototype.workshop.data.FormDraftStore
import com.designprototype.workshop.data.TokenStore
import com.designprototype.workshop.data.WorkshopRepository
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

private const val FORM = "artisan:late-note-test"

private const val EDITED = "artisan:edit:late-note"

private const val SPOKEN = "a minute of speech"

@RunWith(AndroidJUnit4::class)
class LateNoteUiTest {
    @get:Rule
    val compose = createComposeRule()

    private val context = InstrumentationRegistry.getInstrumentation().targetContext.applicationContext
    private val owner = TokenStore(context).getUser()?.id

    @After
    fun forgetTheDrafts() = listOf(FORM, EDITED).forEach { FormDraftStore.clear(context, owner, it) }

    private fun keptNote(form: String = FORM): String = FormDraftStore.load(context, owner, form)?.fields?.get("notes").orEmpty()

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
    fun aSavedArtisanShowsWhatWasChangedSinceTheLastSaveInEveryField() {
        val workshop = draftList(listOf("another-workshop", ""))
        FormDraftStore.save(
            context, owner, EDITED,
            mapOf(
                "name" to "Asha Devi", "address" to "new lane", "notes" to "server note $SPOKEN",
                "workshop" to workshop, "dos" to draftList(listOf("dry in the shade", "stack loosely")),
            ),
        )
        val tokens = TokenStore(context)
        val repository = WorkshopRepository(ApiClient.create(tokens), tokens)
        val saved = ArtisanDetailDto(
            id = "late-note", name = "Asha", address = "old lane", notes = "server note", dos = "1. dry in the shade",
        )
        compose.setContent {
            DesignWorkshopTheme(darkTheme = false) {
                Column(Modifier.verticalScroll(rememberScrollState())) {
                    ArtisanForm(repository, emptyList(), editing = saved, onDone = {}, onError = {})
                }
            }
        }
        listOf("server note $SPOKEN", "Asha Devi", "new lane", "stack loosely").forEach(::waitForField)
        field(SPOKEN)[0].performScrollTo().performTextInput("typed later ")
        compose.waitUntil(10_000) { "typed later" in keptNote(EDITED) }
        assertEquals("The chosen workshop was lost.", workshop, FormDraftStore.load(context, owner, EDITED)?.fields?.get("workshop"))
        listOf("server note", SPOKEN).forEach { assertTrue("Typing erased $it: ${keptNote(EDITED)}", it in keptNote(EDITED)) }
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
