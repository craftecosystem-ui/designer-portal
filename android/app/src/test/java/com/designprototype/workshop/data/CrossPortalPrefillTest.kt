package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import com.designprototype.workshop.ui.StatedPlace
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import com.designprototype.workshop.draftMatch
import com.designprototype.workshop.toDraft

class CrossPortalPrefillTest {
    private val json = Json { ignoreUnknownKeys = true }

    private val answer = """
        {"match": {"remoteArtisanId": "fr1", "matchedBy": "AADHAAR",
          "fields": {"name": " Meena Devi ", "gender": "Female", "dateOfBirth": "1980-05-01T00:00:00",
                     "pehchanCardAvailable": true, "pehchanCardNumber": "PEH12345", "experienceYears": 20,
                     "phone": "", "place": "Bhuj"},
          "identityFields": ["name", "localName", "gender", "dateOfBirth", "pehchanCardAvailable", "pehchanCardNumber"],
          "craft": {"code": "bandhani", "name": "Bandhani", "craftId": "c-local", "craftName": "Bandhej"},
          "statedAddress": {"state": "Gujarat", "district": "Kachchh", "village": null},
          "unknownKey": 1}}
    """.trimIndent()

    @Test
    fun aMatchFillsTheFormAndLeavesBlanksAlone() {
        val match = json.decodeFromString(CrossPortalLookupDto.serializer(), answer).match!!
        val prefill = CrossPortalPrefill.from(match)
        assertEquals("Meena Devi", prefill.name)
        assertEquals("1980-05-01", prefill.dateOfBirth)
        assertEquals(20, prefill.experienceYears)
        assertEquals("c-local", prefill.craftId)
        assertNull("an empty phone is not a value", prefill.phone)
        assertNull(prefill.localName)
        assertEquals("Meena Devi · Bandhani · Kachchh", CrossPortalPrefill.summary(match))
    }

    @Test
    fun theConsentNamesEverythingTheLookupSends() {
        val words = CrossPortalCopy.consent(null)
        for (item in listOf("phone number", "address", "place", "craft", "date of birth", "Pehchan card")) {
            assertTrue("consent lacks: $item", words.contains(item))
        }
        assertEquals(
            "The artisan agrees to share their name and phone number between the two portals",
            CrossPortalCopy.consent("name and phone number"),
        )
        assertEquals("x", json.decodeFromString(CrossPortalStatusDto.serializer(), """{"enabled":true,"sharedFields":"x"}""").sharedFields)
    }

    @Test
    fun aTypedPehchanNumberSurvivesAMatchThatHasNone() {
        val none = CrossPortalPrefill(pehchanCardAvailable = false)
        val kept = CrossPortalPrefill.keepTypedPehchan(none, " PEH777 ")
        assertEquals(true, kept.pehchanCardAvailable)
        assertEquals("PEH777", kept.pehchanCardNumber)
        val theirs = CrossPortalPrefill(pehchanCardNumber = "PEH1")
        assertEquals("PEH1", CrossPortalPrefill.keepTypedPehchan(theirs, "PEH777").pehchanCardNumber)
        assertEquals(none, CrossPortalPrefill.keepTypedPehchan(none, ""))
    }

    @Test
    fun aRefreshHandsTheFormOnlyTheChangedIdentityValues() {
        val refreshed = json.decodeFromString(
            CrossPortalRefreshDto.serializer(),
            """{"link":{"linked":true},"changed":["name","dateOfBirth"],"artisan":{"id":"a1","name":"Meena Bai","gender":"Female","dateOfBirth":"1981-01-02T00:00:00","phone":"1"}}""",
        )
        val values = CrossPortalPrefill.fromRefreshed(refreshed.artisan!!, refreshed.changed)
        assertEquals("Meena Bai", values.name)
        assertEquals("1981-01-02", values.dateOfBirth)
        assertNull("gender did not change", values.gender)
        assertNull(json.decodeFromString(CrossPortalRefreshDto.serializer(), """{"changed":[]}""").artisan)
    }

    @Test
    fun theStatedAddressGoesOntoTheFixWithoutMovingIt() {
        val here = LocationRequest(latitude = 23.2, longitude = 69.6)
        val next = CrossPortalPrefill.withStatedAddress(here, CrossPortalAddressDto("Gujarat", "Kachchh", " Nirona "))
        assertEquals("Gujarat", next.state)
        assertEquals("Kachchh", next.district)
        assertEquals("Nirona", next.village)
        assertEquals(23.2, next.latitude, 0.0)
        val noState = CrossPortalPrefill.withStatedAddress(here, CrossPortalAddressDto(null, "Kachchh", null))
        assertNull(noState.district)
        val chosen = here.copy(state = "Rajasthan", district = "Jaipur")
        assertEquals("a place already chosen stays", chosen.copy(village = "Nirona"), CrossPortalPrefill.withStatedAddress(chosen, CrossPortalAddressDto("Gujarat", "Kachchh", "Nirona")))
        assertEquals("without a fix it waits in the form", StatedPlace("Gujarat", "Kachchh"), CrossPortalPrefill.withStatedAddress(StatedPlace(), CrossPortalAddressDto("Gujarat", "Kachchh", null)))
    }

    @Test
    fun anotherArtisanLeavesNothingOfTheOneBefore() {
        val first = CrossPortalAddressDto("Gujarat", "Kachchh", "Nirona")
        val filled = CrossPortalPrefill.withStatedAddress(StatedPlace(), first)
        assertEquals("no address on record", StatedPlace(), CrossPortalPrefill.withStatedAddress(filled, null, first))
        assertEquals(StatedPlace("Assam", "Kamrup"), CrossPortalPrefill.withStatedAddress(filled, CrossPortalAddressDto("Assam", "Kamrup", null), first))
        val typed = filled.copy(state = "Rajasthan", district = "Jaipur", pincode = "302001")
        assertEquals("what was typed stays", typed.copy(village = ""), CrossPortalPrefill.withStatedAddress(typed, null, first))
        val fix = CrossPortalPrefill.withStatedAddress(LocationRequest(latitude = 23.2, longitude = 69.6), first)
        assertEquals(LocationRequest(latitude = 23.2, longitude = 69.6), CrossPortalPrefill.withStatedAddress(fix, null, first))

        val match = CrossPortalMatchDto("fr1", "CARD", CrossPortalFieldsDto(name = "Meena", phone = "98250"), statedAddress = first, consentBasis = "ASKED")
        assertEquals("a draft forgot whose values it holds", match, draftMatch(match.toDraft()))
        assertNull("a draft of 0.0.12 has none", draftMatch(""))

        assertEquals("", CrossPortalPrefill.taken("98250", "98250", null, ""))
        assertEquals("typed", CrossPortalPrefill.taken("typed", "98250", null, ""))
        assertEquals("theirs", CrossPortalPrefill.taken("98250", "98250", "theirs", ""))
        assertEquals("nothing was filled before", "98250", CrossPortalPrefill.taken("98250", null, null, ""))
    }

    private class FakeCrossPortalApi(private val reply: ResolveCardDto) : CrossPortalApi {
        var sent: ResolveCardRequest? = null
        override suspend fun status() = CrossPortalStatusDto(enabled = true)
        override suspend fun lookup(body: CrossPortalLookupRequest) = CrossPortalLookupDto()
        override suspend fun link(id: String) = CrossPortalLinkDto()
        override suspend fun consent(id: String, purpose: String) = ArtisanConsentDto(artisanId = id)
        override suspend fun createLink(id: String, body: CrossPortalLinkRequest) = CrossPortalLinkDto()
        override suspend fun refresh(id: String) = CrossPortalRefreshDto()
        override suspend fun unlink(id: String) = CrossPortalLinkDto()
        override suspend fun resolveCard(body: ResolveCardRequest): ResolveCardDto {
            sent = body
            return reply
        }
    }

    @Test
    fun aScannedFieldRepositoryCardFillsTheFormFromItsMatch() {
        val matchJson = answer.substringAfter("\"match\": ").substringBeforeLast("}")
        val remote = json.decodeFromString(
            ResolveCardDto.serializer(),
            """{"status": "REMOTE", "issuer": "F", "needsConsent": false, "match": $matchJson}""",
        )
        val api = FakeCrossPortalApi(remote)
        val found = kotlinx.coroutines.runBlocking { CrossPortalClient(api).lookupByCard(" F-ABCDE-FGHJK-MN ") }
        assertTrue(found is CrossPortalCardAnswer.Match)
        assertEquals("fr1", (found as CrossPortalCardAnswer.Match).match.remoteArtisanId)
        assertEquals("Meena Devi", CrossPortalPrefill.from(found.match).name)
        assertEquals(ResolveCardRequest("F-ABCDE-FGHJK-MN", source = "ANDROID", consent = true), api.sent)
    }
}
