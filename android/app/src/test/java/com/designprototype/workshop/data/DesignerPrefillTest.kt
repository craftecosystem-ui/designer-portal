package com.designprototype.workshop.data

import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Test

class DesignerPrefillTest {

    private val full = DesignerProfileDto(
        userId = "u1",
        displayName = "Latha Rao",
        localName = "ಲತಾ ರಾವ್",
        designation = "Senior Designer",
        institution = "NID Ahmedabad",
        department = "Textile Design",
        qualification = "M.Des",
        specialisation = "Weaving",
        experienceYears = 12,
        experienceMonths = 6,
        biography = "Works with handloom clusters.",
        phone = "98765 43210",
        phoneCountryCode = "+91",
        email = "latha@example.org",
        website = "https://example.org",
        addressLine = "12 Nagar Road\nNear the temple",
        city = "Jaipur",
        state = "Rajasthan",
        pincode = "302001",
        photoMediaId = "media-photo",
        signatureMediaId = "media-sign",
        cvMediaId = "media-cv",
        empanelmentNo = "EMP-42",
        empanelmentDate = "2026-08-25T00:00:00.000Z",
    )

    private val values = designerPrefillFromProfile(full, "Account Name")

    private val stage = StageDto(
        key = "workshopPlan",
        entities = listOf(
            EntityDto(
                key = "plan",
                cardinality = "SINGLETON",
                fields = listOf(
                    FieldDto(key = "designerName"),
                    FieldDto(key = "designerInstitution"),
                    FieldDto(key = "designerPhone"),
                    FieldDto(key = "designerCity", deprecated = true),
                ),
            ),
            EntityDto(key = "rows", cardinality = "COLLECTION", fields = listOf(FieldDto(key = "designerEmail"))),
        ),
    )

    @Test
    fun only_empty_boxes_are_filled_and_typed_ones_are_kept() {
        val current: Map<String, JsonElement> = mapOf(
            "designerName" to JsonPrimitive("Typed by the designer"),
            "designerInstitution" to JsonPrimitive("  "),
        )
        val filled = designerPrefillIntoEmpty(stage, current, values)
        assertEquals(setOf("designerInstitution", "designerPhone"), filled.keys)
        assertEquals("NID Ahmedabad", (filled["designerInstitution"] as JsonPrimitive).content)
    }

    @Test
    fun keys_outside_the_stage_singletons_and_deprecated_fields_are_never_written() {
        val filled = designerPrefillIntoEmpty(stage, emptyMap(), values)
        assertFalse("designerEmail" in filled)
        assertFalse("designerCity" in filled)
        assertFalse("designerAddress" in filled)
    }

    @Test
    fun a_queued_save_becomes_the_cached_profile_and_keeps_the_location() {
        val previous = DesignerProfileDto(userId = "u1", location = LocationDto(latitude = 1.0, longitude = 1.0, state = "Goa"))
        val body = DesignerProfileUpdateBody(displayName = "New Name", institution = "NIFT")
        val next = body.asProfile(previous)
        assertEquals("New Name", next.displayName)
        assertEquals("NIFT", next.institution)
        assertEquals("Goa", next.location?.state)
    }
}
