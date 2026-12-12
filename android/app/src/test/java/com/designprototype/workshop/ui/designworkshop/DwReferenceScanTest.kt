package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.data.DwEncodeResult
import com.designprototype.workshop.data.DwReferenceList
import com.designprototype.workshop.data.DwReferenceOption
import com.designprototype.workshop.data.DwReferenceResponseDto
import com.designprototype.workshop.data.DwWorkshopCodeRef
import com.designprototype.workshop.data.DwWorkshopRecordType
import com.designprototype.workshop.data.FieldDto
import com.designprototype.workshop.data.encodeWorkshopCode
import com.designprototype.workshop.data.unresolvedWorkshopCodeMessage
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DwReferenceScanTest {

    private fun refField(key: String, label: String, model: String, filterBy: String = "") =
        FieldDto(key = key, label = label, type = "REF", refModel = model, refFilterBy = filterBy)

    private val artisanBox = refField("artisanRef", "Artisan", "Artisan")
    private val productBox = refField("productRef", "Documented product", "ProductDocumentation", "artisanRef")
    private val prototypeBox = refField("prototypeRef", "Prototype", "DwPrototype")

    private fun codeFor(type: DwWorkshopRecordType, id: String): String =
        when (val encoded = encodeWorkshopCode(type, id)) {
            is DwEncodeResult.Ok -> encoded.code
            is DwEncodeResult.Refused ->
                throw AssertionError("the test's own fixture is not encodable: ${encoded.message}")
        }

    private fun option(id: String, label: String = "Latha Devi", filterValue: String = "") =
        DwReferenceOption(
            id = id,
            label = label,
            hint = "Barpali",
            filterValue = filterValue,
            data = buildJsonObject { put("name", JsonPrimitive(label)) },
        )

    private fun cachedList(vararg options: DwReferenceOption, filteredBy: String = "") =
        DwReferenceList(
            model = "Artisan",
            filteredBy = filteredBy,
            items = options.toList(),
            fetchedAt = "",
        )

    private fun refusalOf(step: DwScanStep): String {
        val settled = step as? DwScanStep.Settled
            ?: throw AssertionError("expected a settled answer, got $step")
        val refused = settled.answer as? DwScanAnswer.Refused
            ?: throw AssertionError("expected a refusal, got ${settled.answer}")
        return refused.message
    }

    private fun pickOf(step: DwScanStep): DwReferenceOption {
        val settled = step as? DwScanStep.Settled
            ?: throw AssertionError("expected a settled answer, got $step")
        val pick = settled.answer as? DwScanAnswer.Pick
            ?: throw AssertionError("expected a pick, got ${settled.answer}")
        return pick.option
    }

    private fun messageOf(answer: DwScanAnswer): String =
        (answer as? DwScanAnswer.Refused)?.message
            ?: throw AssertionError("expected a refusal, got $answer")

    @Test
    fun `a tool tag read into an artisan picker is refused, and the sentence names both and the box`() {
        val message = refusalOf(
            dwScanLocalStep(
                scanned = codeFor(DwWorkshopRecordType.TOOL, "ctool0000000000000000001"),
                field = artisanBox,
                list = cachedList(option("cart0000000000000000001")),
                parentId = "",
            )
        )
        assertTrue("the sentence does not say what was read: $message", message.contains("a tool"))
        assertTrue("the sentence does not say what is wanted: $message", message.contains("an artisan"))
        assertTrue("the sentence does not name the box: $message", message.contains("“Artisan”"))
    }

    @Test
    fun `a card for a record this device already holds is picked with no server at all`() {
        val cached = option("cart0000000000000000001")
        val step = dwScanLocalStep(
            scanned = codeFor(DwWorkshopRecordType.ARTISAN, "cart0000000000000000001"),
            field = artisanBox,
            list = cachedList(cached, option("cart0000000000000000002", "Ram Kumar")),
            parentId = "",
        )
        assertEquals(cached, pickOf(step))
    }

    @Test
    fun `a cached record on an unnarrowed cascaded list is asked about, not picked`() {
        val step = dwScanLocalStep(
            scanned = codeFor(DwWorkshopRecordType.PRODUCT, "cprod000000000000000001"),
            field = productBox,
            list = cachedList(option("cprod000000000000000001", "Sambalpuri saree")),
            parentId = "cart0000000000000000001",
        )
        assertTrue("a product from an unnarrowed list was picked: $step", step is DwScanStep.AskServer)
    }

    @Test
    fun `an out-of-scope row is never offered as a choice`() {
        val answer = dwScanServerAnswer(
            field = productBox,
            ref = DwWorkshopCodeRef(DwWorkshopRecordType.PRODUCT, "cprod000000000000000001"),
            payload = DwReferenceResponseDto(
                options = emptyList(),
                outOfScope = true,
                outOfScopeOption = option("cprod000000000000000001", "Sambalpuri saree"),
            ),
            cascadeLabel = "",
        )
        assertTrue("an excluded record was linked to the row: $answer", answer is DwScanAnswer.Refused)
    }

    @Test
    fun `a record that does not exist and one this designer may not see read identically`() {
        val ref = DwWorkshopCodeRef(DwWorkshopRecordType.ARTISAN, "cart0000000000000000009")
        val absent = dwScanServerAnswer(artisanBox, ref, DwReferenceResponseDto(options = emptyList()), "")
        val forbidden = dwScanServerAnswer(
            artisanBox,
            ref,
            DwReferenceResponseDto(options = emptyList(), outOfScope = false),
            "",
        )
        assertEquals(messageOf(absent), messageOf(forbidden))
    }

    @Test
    fun `a record the server resolves by id is picked, with the label and data it sent`() {
        val served = option("cart0000000000000000009", "Ram Kumar")
        val answer = dwScanServerAnswer(
            field = artisanBox,
            ref = DwWorkshopCodeRef(DwWorkshopRecordType.ARTISAN, "cart0000000000000000009"),
            payload = DwReferenceResponseDto(model = "Artisan", options = listOf(served)),
            cascadeLabel = "",
        )
        assertEquals(served, (answer as DwScanAnswer.Pick).option)
    }

    @Test
    fun `a prototype tag printed from a client key resolves to the row's real id`() {
        val row = DwReferenceOption(id = "centry00000000000000001", label = "Bag, second attempt")
        val answer = dwScanServerAnswer(
            field = prototypeBox,
            ref = DwWorkshopCodeRef(DwWorkshopRecordType.PROTOTYPE, "k-9f2c1a4e-0000-4000-8000-000000000001"),
            payload = DwReferenceResponseDto(model = "DwPrototype", options = listOf(row)),
            cascadeLabel = "",
        )
        assertEquals("centry00000000000000001", (answer as DwScanAnswer.Pick).option.id)
    }

    @Test
    fun `a truncated answer is never read for a row, because it is a server that ignored the id`() {
        val answer = dwScanServerAnswer(
            field = prototypeBox,
            ref = DwWorkshopCodeRef(DwWorkshopRecordType.PROTOTYPE, "k-9f2c1a4e-0000-4000-8000-000000000001"),
            payload = DwReferenceResponseDto(
                model = "DwPrototype",
                options = listOf(DwReferenceOption(id = "centry00000000000000001", label = "Whatever sorts first")),
                truncated = true,
            ),
            cascadeLabel = "",
        )
        assertTrue("a row was read out of an unnarrowed list: $answer", answer is DwScanAnswer.Refused)
    }

    @Test
    fun `the client-key fallback is for prototype tags only`() {
        val answer = dwScanServerAnswer(
            field = artisanBox,
            ref = DwWorkshopCodeRef(DwWorkshopRecordType.ARTISAN, "cart0000000000000000009"),
            payload = DwReferenceResponseDto(
                model = "Artisan",
                options = listOf(option("cart0000000000000000001", "Somebody else")),
            ),
            cascadeLabel = "",
        )
        assertTrue("an unrelated single option was linked to the row: $answer", answer is DwScanAnswer.Refused)
    }
}
