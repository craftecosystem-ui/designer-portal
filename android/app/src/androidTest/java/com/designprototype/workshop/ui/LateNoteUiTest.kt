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
import androidx.compose.ui.test.hasClickAction
import androidx.compose.ui.test.hasContentDescription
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
import com.designprototype.workshop.ProductForm
import com.designprototype.workshop.ToolForm
import com.designprototype.workshop.data.ApiClient
import com.designprototype.workshop.data.ArtisanDetailDto
import com.designprototype.workshop.data.ArtisanDto
import com.designprototype.workshop.data.CarryContext
import com.designprototype.workshop.data.CarryContextStore
import com.designprototype.workshop.data.CraftCatalogueCache
import com.designprototype.workshop.data.CraftDto
import com.designprototype.workshop.data.FormDraftStore
import com.designprototype.workshop.data.TokenStore
import com.designprototype.workshop.data.UserDto
import com.designprototype.workshop.data.WorkshopRepository
import java.io.File
import kotlinx.coroutines.runBlocking
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

private const val FORM = "artisan:late-note-test"

private const val EDITED = "artisan:edit:late-note"

private const val SPOKEN = "a minute of speech"

private const val PRODUCT = "product:new:"

private const val TOOL = "tool:new:"

private val CRAFTS = listOf(CraftDto(id = "embroidery", name = "Kutch Embroidery"), CraftDto(id = "weaving", name = "Bhujodi Weaving"))

private val PEOPLE = listOf(
    ArtisanDto(id = "asha", name = "Asha Ben", place = "Nirona", status = "APPROVED", craftId = "embroidery"),
    ArtisanDto(id = "bina", name = "Bina Ben", place = "", status = "APPROVED", craftId = "embroidery"),
    ArtisanDto(id = "chand", name = "Chand Bibi", place = "Bagru", status = "APPROVED"),
    ArtisanDto(id = "dev", name = "Dev Lal", place = "Bhujodi", status = "APPROVED", craftId = "weaving"),
)

@RunWith(AndroidJUnit4::class)
class LateNoteUiTest {
    @get:Rule
    val compose = createComposeRule()

    private val context = InstrumentationRegistry.getInstrumentation().targetContext.applicationContext
    private val owner = TokenStore(context).getUser()?.id

    @After
    fun forgetTheDrafts() {
        listOf(FORM, EDITED).forEach { FormDraftStore.clear(context, owner, it) }
        CraftCatalogueCache.forget()
        catalogue.delete()
        signedIn?.let { user ->
            listOf(PRODUCT, TOOL).forEach { FormDraftStore.clear(context, user, it) }
            CarryContextStore(context).clear(user)
            TokenStore(context).setUser(before)
        }
    }

    private val before = TokenStore(context).getUser()

    private val catalogue = File(context.cacheDir, "late-note-crafts.json")

    private var signedIn: String? = null

    private var lists by mutableStateOf(CarryScopeState.LOADED)

    private fun startWithAsha(user: String, form: String, crafts: List<String>, name: String = "Asha Ben", id: String = "asha") {
        signedIn = user
        TokenStore(context).setUser(UserDto(id = user, email = "$user@example.org", name = user, role = "DESIGNER"))
        CarryContextStore(context).clear(user)
        val hers = mapOf("artisanName" to name, "place" to "Nirona", "craftName" to "Kutch Embroidery")
        FormDraftStore.save(
            context, user, form,
            hers + if (form == PRODUCT) mapOf("productName" to "Toran", "craftId" to "embroidery", "artisanId" to id)
            else mapOf("toolkitName" to "Toran", "craftIds" to draftList(crafts), "artisanIds" to draftList(listOf(id))),
        )
    }

    private fun show(form: String, name: String = "Asha Ben") {
        val tokens = TokenStore(context)
        val repository = WorkshopRepository(ApiClient.create(tokens), tokens)
        compose.setContent {
            DesignWorkshopTheme(darkTheme = false) {
                Column(Modifier.verticalScroll(rememberScrollState())) {
                    if (form == PRODUCT) ProductForm(repository, CRAFTS, PEOPLE, lists, onDone = {}, onError = {})
                    else ToolForm(repository, CRAFTS, PEOPLE, lists, onDone = {}, onError = {})
                }
            }
        }
        waitForField(name)
    }

    private fun kept(form: String) = FormDraftStore.load(context, signedIn, form)?.fields.orEmpty()

    private fun openArtisans() =
        compose.onNode(hasContentDescription("(fills artisan + place)", substring = true)).performScrollTo().performClick()

    private fun row(name: String) = hasText(name, substring = true) and hasClickAction() and hasSetTextAction().not()

    private fun tap(name: String) {
        compose.waitUntil(10_000) { compose.onAllNodes(row(name)).fetchSemanticsNodes().isNotEmpty() }
        compose.onNode(row(name)).performClick()
    }

    @Test
    fun anotherArtisanLeavesNothingOfTheFirstOnAProduct() {
        startWithAsha("change-product", PRODUCT, listOf("embroidery"))
        show(PRODUCT)
        openArtisans()
        compose.waitUntil(10_000) { compose.onAllNodes(row("Bina Ben")).fetchSemanticsNodes().isNotEmpty() }
        listOf("Chand Bibi", "Dev Lal").forEach { compose.onAllNodes(row(it)).assertCountEquals(0) }
        tap("Bina Ben")
        compose.waitUntil(10_000) { kept(PRODUCT)["artisanId"] == "bina" }
        val now = kept(PRODUCT)
        assertEquals(listOf("Bina Ben", "", "embroidery", "Toran"), listOf("artisanName", "place", "craftId", "productName").map(now::get))
        assertTrue("Something of Asha stayed: $now", now.values.none { "asha" in it.lowercase() || "Nirona" in it })
    }

    @Test
    fun anotherArtisanLeavesNothingOfTheFirstOnAToolAndCarriesTheirOwnCraft() {
        startWithAsha("change-tool", TOOL, listOf("embroidery", "weaving"))
        show(TOOL)
        openArtisans()
        tap("Asha Ben")
        tap("Dev Lal")
        tap("Done")
        compose.waitUntil(10_000) { parseDraftList(kept(TOOL)["artisanIds"].orEmpty()) == listOf("dev") }
        val now = kept(TOOL)
        assertEquals(listOf("Dev Lal", "Bhujodi", "Toran"), listOf("artisanName", "place", "toolkitName").map(now::get))
        assertTrue("Something of Asha stayed: $now", now.values.none { "asha" in it.lowercase() || "Nirona" in it })
        val next = CarryContextStore(context).read(signedIn)?.context
        assertEquals(listOf("dev", "weaving", "Bhujodi Weaving"), listOf(next?.artisanId, next?.craftId, next?.craftName))
    }

    private fun changeCraft(form: String, old: String, new: String) {
        val label = if (form == PRODUCT) "Craft, " else "Linked crafts, "
        compose.onNode(hasContentDescription(label, substring = true)).performScrollTo().performClick()
        (if (form == PRODUCT) listOf(new) else listOf(old, new)).forEach { name ->
            val craft = hasContentDescription(name) and hasClickAction()
            compose.waitUntil(10_000) { compose.onAllNodes(craft).fetchSemanticsNodes().isNotEmpty() }
            compose.onNode(craft).performClick()
        }
        if (form == TOOL) tap("Done")
    }

    private fun serveTheCrafts() {
        val crafts = CRAFTS.joinToString { """{"id":"${it.id}","name":"${it.name}"}""" }
        runBlocking {
            val _ = CraftCatalogueCache.refresh(catalogue) { CraftCatalogueCache.Fetch.Fresh("""{"crafts":[$crafts]}""", null) }
        }
    }

    private fun anotherCraftTakesTheArtisanAlong(user: String, form: String) {
        serveTheCrafts()
        startWithAsha(user, form, listOf("embroidery"))
        show(form)
        val (craft, artisan) = if (form == PRODUCT) "craftId" to "artisanId" else "craftIds" to "artisanIds"
        fun unlinkedFrom(id: String) = compose.waitUntil(10_000) {
            kept(form)[craft] == id && kept(form)[artisan].isNullOrEmpty()
        }
        changeCraft(form, "Kutch Embroidery", "Bhujodi Weaving")
        unlinkedFrom("weaving")
        assertEquals(listOf("", ""), listOf("artisanName", "place").map(kept(form)::get))
        openArtisans()
        tap("Dev Lal")
        if (form == TOOL) tap("Done")
        waitForField("Dev Lal")
        compose.onNode(hasSetTextAction() and hasText("Bhujodi")).performScrollTo().performTextInput("Upper ")
        compose.waitUntil(10_000) { "Upper" in kept(form)["place"].orEmpty() }
        val typed = kept(form)["place"]
        changeCraft(form, "Bhujodi Weaving", "Kutch Embroidery")
        unlinkedFrom("embroidery")
        assertEquals(listOf("", typed), listOf("artisanName", "place").map(kept(form)::get))
    }

    @Test
    fun anotherCraftOnAProductTakesTheArtisansNameAndPlaceButNothingTyped() = anotherCraftTakesTheArtisanAlong("craft-product", PRODUCT)

    @Test
    fun anotherCraftOnAToolTakesTheArtisansNameAndPlaceButNothingTyped() = anotherCraftTakesTheArtisanAlong("craft-tool", TOOL)

    private fun aKeptFormIsNotMixed(user: String, form: String) {
        startWithAsha(user, form, listOf("embroidery"))
        CarryContextStore(context).remember(user, CarryContext(artisanId = "dev", artisanName = "Dev Lal", place = "Bhujodi"))
        lists = CarryScopeState.PENDING
        show(form)
        lists = CarryScopeState.LOADED
        compose.waitForIdle()
        field("Dev Lal").assertCountEquals(0)
        field("Bhujodi").assertCountEquals(0)
        waitForField("Nirona")
        compose.onAllNodes(hasText("Continuing with", substring = true)).assertCountEquals(0)
    }

    @Test
    fun aKeptProductIsNotMixedWithTheArtisanLastChosenElsewhere() = aKeptFormIsNotMixed("mixed-product", PRODUCT)

    @Test
    fun aKeptToolIsNotMixedWithTheArtisanLastChosenElsewhere() = aKeptFormIsNotMixed("mixed-tool", TOOL)

    private val noLongerHers = hasText("No longer linked to Asha Ben.")

    private fun linked(form: String) = kept(form)[if (form == PRODUCT) "artisanId" else "artisanIds"].orEmpty()

    private fun anotherNameUndoesTheLink(user: String, form: String) {
        startWithAsha(user, form, listOf("embroidery"))
        show(form)
        compose.waitForIdle()
        compose.onAllNodes(noLongerHers).assertCountEquals(0)
        compose.onNode(hasSetTextAction() and hasText("Asha Ben")).performScrollTo().performTextInput("Nita ")
        compose.waitUntil(10_000) { "Nita" in kept(form)["artisanName"].orEmpty() && linked(form).isEmpty() }
        assertEquals("", kept(form)["place"])
        compose.onNode(noLongerHers).assertExists()
        compose.onNodeWithText("Link again").performScrollTo().performClick()
        compose.waitUntil(10_000) { linked(form) == "asha" }
        assertEquals(listOf("Asha Ben", "Nirona"), listOf("artisanName", "place").map(kept(form)::get))
        compose.onAllNodes(noLongerHers).assertCountEquals(0)
    }

    @Test
    fun anotherNameTypedOnAProductUndoesTheLink() = anotherNameUndoesTheLink("typed-product", PRODUCT)

    @Test
    fun anotherNameTypedOnAToolUndoesTheLink() = anotherNameUndoesTheLink("typed-tool", TOOL)

    private fun aMixedDraftIsUnlinked(user: String, form: String) {
        startWithAsha(user, form, listOf("embroidery"), name = "Nita Typed")
        show(form, "Nita Typed")
        compose.waitUntil(10_000) { linked(form).isEmpty() && kept(form)["place"] == "" }
        assertEquals("Nita Typed", kept(form)["artisanName"])
        compose.onNode(noLongerHers).assertExists()
    }

    @Test
    fun aKeptProductWithAnotherNameThanTheLinkedPersonsIsUnlinked() = aMixedDraftIsUnlinked("mixed-name-product", PRODUCT)

    @Test
    fun aKeptToolWithAnotherNameThanTheLinkedPersonsIsUnlinked() = aMixedDraftIsUnlinked("mixed-name-tool", TOOL)

    @Test
    fun anotherCraftTakesAnArtisanWhoIsNotInTheListAlong() {
        serveTheCrafts()
        startWithAsha("unlisted", PRODUCT, listOf("embroidery"), id = "asha-of-page-two")
        show(PRODUCT)
        changeCraft(PRODUCT, "Kutch Embroidery", "Bhujodi Weaving")
        compose.waitUntil(10_000) { kept(PRODUCT)["craftId"] == "weaving" && linked(PRODUCT).isEmpty() }
        assertEquals(listOf("", ""), listOf("artisanName", "place").map(kept(PRODUCT)::get))
    }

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
