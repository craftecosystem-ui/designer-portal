package com.designprototype.workshop.ui

import com.designprototype.workshop.data.LocationRequest
import com.designprototype.workshop.draftLocation
import com.designprototype.workshop.draftPlace
import com.designprototype.workshop.toDraft
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class FormFieldsKeptTest {
    private lateinit var designWorkshop: File

    private val main = listOf("src/main/java", "app/src/main/java", "android/app/src/main/java")
        .map { File(it, "com/designprototype/workshop/MainActivity.kt") }.first { it.isFile }
        .let { designWorkshop = File(it.parentFile, "ui/designworkshop"); it.readText().replace("\r\n", "\n") }

    @Test
    fun everyFieldOfTheCraftFormIsKeptAndCounts() =
        everyFieldIsKeptAndCounts("CraftForm", atLeast = 9, notFields = setOf("pickedCategoryId", "access"))

    @Test
    fun everyFieldOfTheArtisanFormIsKeptAndCounts() = everyFieldIsKeptAndCounts(
        "ArtisanForm", atLeast = 22,
        notFields = setOf("canReadIdentityCards", "aadhaarDuplicate", "duplicateShown", "duplicateAcked"),
        keptOnly = setOf("crossMatch", "crossCard"),
    )

    @Test
    fun everyFieldOfTheWorkshopFormIsKeptAndCounts() =
        everyFieldIsKeptAndCounts("WorkshopForm", atLeast = 11, notFields = setOf("access", "workshopRefusal", "crafts"))

    @Test
    fun everyFieldOfTheProductFormIsKeptAndCounts() = everyFieldIsKeptAndCounts(
        "ProductForm", atLeast = 24, notFields = setOf("leftArtisan", "linkToCheck"), keptOnly = setOf("takenName", "takenPlace"),
    )

    @Test
    fun everyFieldOfTheToolFormIsKeptAndCounts() = everyFieldIsKeptAndCounts(
        "ToolForm", atLeast = 30, notFields = setOf("knownCraftNames", "knownArtisans", "leftArtisan", "linkToCheck"),
        keptOnly = setOf("mirrorArmed", "takenName", "takenPlace"),
    )

    @Test
    fun everyFieldOfTheProcessFormIsKeptAndCounts() {
        everyFieldIsKeptAndCounts(
            "ProcessForm", atLeast = 9,
            notFields = setOf(
                "products", "artisans", "artisanListState", "artisanRegister", "productRegister", "existingPreMedia",
                "addMenu", "carriedProduct", "artisanProducts", "productsLoading",
            ),
        )
        val step = main.substringAfter("private class ProcessStepUi(").substringBefore("\n}\n")
        val fields = Regex("""va[rl] (\w+)""").findAll(step).map { it.groupValues[1] }
            .filterNot { it.endsWith("Error") || it.endsWith("Focus") || it in setOf("key", "existingMedia") }.toList()
        val kept = form("ProcessForm").draft("snapshot = ", "restore = ")
        assertTrue("The step's fields were not found: $fields", fields.size >= 6)
        assertEquals("Fields of a step missing from the draft", emptyList<String>(), fields.filterNot { "step.$it" in kept })
    }

    @Test
    fun everythingChosenAboutAPhotographIsKept() {
        val media = main.substringAfter("internal class MediaCaptureState {").substringBefore("\n}\n")
        val chosen = Regex("""^    va[rl] (\w+)""", RegexOption.MULTILINE).findAll(media).map { it.groupValues[1] }
            .filterNot { it.startsWith("staged") }.toList()
        assertTrue("The choices were not found: $chosen", chosen.size >= 3)
        val kept = main.substringAfter("fun MediaCaptureState.draftFields(").substringBefore("\n)\n")
        val restored = main.substringAfter("fun MediaCaptureState.restoreDraft(").substringBefore("\n}\n")
        assertEquals("Not in the draft", emptyList<String>(), chosen.filterNot { Regex("""to \(?$it\b""").containsMatchIn(kept) })
        assertEquals("Not put back", emptyList<String>(), chosen.filterNot { "$it = " in restored })
    }

    @Test
    fun stateAndDistrictOutliveTheFormWithoutAPin() {
        val chosen = StatedPlace(state = "Gujarat", district = "Kachchh")
        val back = draftPlace(chosen.toDraft())
        assertEquals(chosen, back)
        assertEquals("a draft of 0.0.12 has none", StatedPlace(), draftPlace(""))
        val fix = LocationRequest(latitude = 23.2, longitude = 69.6)
        assertEquals("no pin in the draft, none now", null, draftLocation("", back, null))
        val here = draftLocation("", back, fix)!!
        assertEquals(listOf("Gujarat", "Kachchh"), listOf(here.state, here.district))
        val saved = draftLocation("""{"latitude":1.0,"longitude":2.0,"state":"Assam","district":"Kamrup"}""", StatedPlace(), fix)!!
        assertEquals("the draft's own place wins", listOf("Assam", "Kamrup"), listOf(saved.state, saved.district))
        val editors = main.split("        LocationAddressEditor(\n").drop(1).map { it.substringBefore("\n        )") }
        assertTrue("A form keeps no place: $editors", editors.size >= 2 && editors.all { "kept = " in it })
        val sections = listOf("DwLocationField", "DesignerProfileScreen").flatMap { screen ->
            File(designWorkshop, "$screen.kt").readText().replace("\r\n", "\n").split(Regex("""\n +LocationFieldsSection\(\n""")).drop(1)
        }.map { it.substringBefore("onMessage = ") }
        assertTrue("A stage or the profile keeps no place: $sections", sections.size == 3 && sections.all { "kept = " in it })
        listOf("CraftForm", "ArtisanForm", "WorkshopForm", "ProductForm", "ToolForm").forEach {
            assertTrue("$it: a chosen place does not count", "!media.place.isEmpty" in form(it).substringBefore("RegisterUnsavedGuard("))
        }
    }

    private fun everyFieldIsKeptAndCounts(
        form: String,
        atLeast: Int,
        notFields: Set<String> = emptySet(),
        keptOnly: Set<String> = emptySet(),
    ) {
        val body = form(form)
        val counting = checkNotNull(COUNTING.find(body)) { "$form has no signature of its fields." }.range.first
        val fields = REMEMBERED.findAll(body.substring(0, counting)).map { it.groupValues[1] }
            .filterNot { it.endsWith("Error") || it in NEVER_FIELDS || it in notFields }.toList()
        assertTrue("$form: only ${fields.size} fields were found: $fields", fields.size >= atLeast)
        val kept = body.draft("snapshot = ", "restore = ")
        val restored = body.draft("restore = ", "\n        },\n    )")
        val counted = body.substring(counting, body.indexOf("\n    )\n", body.indexOf("val dirty = ", counting)))
        fun missing(text: String, among: List<String> = fields, after: String = """\b""") =
            among.filterNot { Regex("""\b$it$after""").containsMatchIn(text) }
        assertEquals("$form: fields missing from the draft", emptyList<String>(), missing(QUOTED.replace(kept, "")))
        assertEquals(
            "$form: fields not put back from the draft", emptyList<String>(),
            missing(restored, after = """( = |\.restoreDraft\(|\.clear\()"""),
        )
        assertEquals("$form: fields that do not count as a change", emptyList<String>(), missing(counted, fields - keptOnly))
    }

    private fun form(name: String): String = main.substringAfter("fun $name(", "").also { check(it.isNotEmpty()) { "$name is gone." } }

    private fun String.draft(from: String, to: String): String =
        substringAfter("= rememberFormDraft(").substringAfter(from).substringBefore(to)

    private companion object {
        val REMEMBERED = Regex(
            """^    va[rl] (\w+)(?:: [^=\n]+)? (?:by|=) remember(?!FormDraft|FormCarry|CoroutineScope)(?![^\n]*FocusRequester)""",
            RegexOption.MULTILINE,
        )
        val COUNTING = Regex("""val \w+Sig: \(\) -> String|fun formSignature\(\)""")
        val QUOTED = Regex(""""[^"$]*"""")
        val NEVER_FIELDS = setOf("refusal", "saving", "canSetStatus")
    }
}
