package com.designprototype.workshop.data

import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DwWorkshopCodesTest {

    @Test
    fun `what a human does to a printed code is tolerated, what it means is not`() {
        val code = "DPW1:A:CMSIK2JG8000EH8XC1LCY661A:NEWD"

        assertEquals(EXPECTED_REF, refOf(decodeWorkshopCode(code.lowercase())))
        assertEquals(EXPECTED_REF, refOf(decodeWorkshopCode(formatWorkshopCodeForPrint(code))))
        assertEquals(EXPECTED_REF, refOf(decodeWorkshopCode("  $code\n")))

        assertEquals("5QVC", workshopCodeCheck("DPW1:P:CMT0PROTOTYPE0001ABC"))
        assertTrue(decodeWorkshopCode("DPW1:P:CMT0PROTOTYPE0001ABC:5QVC") is DwDecodeResult.Ok)
        assertEquals("1HDH", workshopCodeCheck("DPW1:P:CM0000001MPROTOTYPE"))
        for (typed in listOf("1HDH", "IHDH", "LHDH")) {
            val decoded = decodeWorkshopCode("DPW1:P:CM0000001MPROTOTYPE:$typed")
            assertEquals("cm0000001mprototype", refOf(decoded)?.id)
            assertEquals("DPW1:P:CM0000001MPROTOTYPE:1HDH", (decoded as DwDecodeResult.Ok).code)
        }
        assertEquals("0N94", workshopCodeCheck("DPW1:P:CM00000010PROTOTYPE"))
        assertTrue(decodeWorkshopCode("DPW1:P:CM00000010PROTOTYPE:ON94") is DwDecodeResult.Ok)
        assertEquals(DwDecodeRefusal.CHECK_FAILED, refusalOf(decodeWorkshopCode("DPW1:P:CM00000010PROTOTYPE:UN94")))
    }

    @Test
    fun `a corrupted code is refused, and refused for the right reason`() {
        val good = "DPW1:A:CMSIK2JG8000EH8XC1LCY661A:NEWD"

        val oneOff = decodeWorkshopCode(good.replace("CMSIK2JG8", "CMSIK2JG9"))
        assertEquals(DwDecodeRefusal.CHECK_FAILED, refusalOf(oneOff))

        assertEquals(
            DwDecodeRefusal.CHECK_FAILED,
            refusalOf(decodeWorkshopCode("DPW1:A:CMSIK2JG8000EH8XC1LCY661:NEWD"))
        )
        assertEquals(DwDecodeRefusal.MALFORMED, refusalOf(decodeWorkshopCode("DPW1:A:CM:NEWD")))
        assertEquals(
            DwDecodeRefusal.MALFORMED,
            refusalOf(decodeWorkshopCode("DPW1:A:CMSIK2JG8000EH8XC1LCY6_1A:NEWD"))
        )
        assertEquals(DwDecodeRefusal.CHECK_FAILED, refusalOf(decodeWorkshopCode("DPW1:A:CMSIK2JG8000EH8XC1LCY661A:NEW")))
        assertEquals(DwDecodeRefusal.CHECK_FAILED, refusalOf(decodeWorkshopCode("DPW1:A:CMSIK2JG8000EH8XC1LCY661A:NEWDD")))

        for (foreign in listOf("https://example.org/artisans/abc", "4006381333931", "", "   ")) {
            assertNotEquals(
                "'$foreign' must not be reported as a damaged workshop code",
                DwDecodeRefusal.CHECK_FAILED,
                refusalOf(decodeWorkshopCode(foreign))
            )
        }
        assertEquals(
            DwDecodeRefusal.NOT_A_WORKSHOP_CODE,
            refusalOf(decodeWorkshopCode("https://example.org/x"))
        )
        assertEquals(DwDecodeRefusal.EMPTY, refusalOf(decodeWorkshopCode(null)))
        assertEquals(DwDecodeRefusal.EMPTY, refusalOf(decodeWorkshopCode("   ")))
        assertEquals(DwDecodeRefusal.NOT_A_WORKSHOP_CODE, refusalOf(decodeWorkshopCode("$good:EXTRA")))
        assertEquals(
            DwDecodeRefusal.NOT_A_WORKSHOP_CODE,
            refusalOf(decodeWorkshopCode("DPW1:A:CMSIK2JG8000EH8XC1LCY661A"))
        )
    }

    @Test
    fun `no sensitive field can be encoded, whatever a caller hands over`() {
        assertEquals(DwEncodeRefusal.ID_LOOKS_SENSITIVE, refusalOf(encodeWorkshopCode("artisan", "234567890123")))
        assertEquals(DwEncodeRefusal.ID_LOOKS_SENSITIVE, refusalOf(encodeWorkshopCode("artisan", "2345 6789 0123")))
        assertEquals(DwEncodeRefusal.ID_LOOKS_SENSITIVE, refusalOf(encodeWorkshopCode("artisan", "2345-6789-0123")))
        assertEquals(DwEncodeRefusal.ID_LOOKS_SENSITIVE, refusalOf(encodeWorkshopCode("artisan", "XXXX XXXX 9012")))
        assertEquals(DwEncodeRefusal.ID_LOOKS_SENSITIVE, refusalOf(encodeWorkshopCode("artisan", "VW1234567890")))

        for (value in listOf("Ram Kumar", "ram@example.org", "+91 98765 43210", "Bagru, Rajasthan", "ram", "", null)) {
            assertTrue(
                "encoding '$value' must be refused",
                encodeWorkshopCode("artisan", value) is DwEncodeResult.Refused
            )
        }

        assertEquals(
            DwEncodeRefusal.ID_NOT_AN_IDENTIFIER,
            refusalOf(encodeWorkshopCode("artisan", "CmSik2jg8000eh8xc1lcy661a"))
        )
        for (notARecord in listOf("designer", "location", "user", "review", "Artisan", "")) {
            assertEquals(
                "encoding a “$notARecord” must be refused as an unknown record type",
                DwEncodeRefusal.UNKNOWN_RECORD_TYPE,
                refusalOf(encodeWorkshopCode(notARecord, ARTISAN_ID))
            )
        }
    }

    @Test
    fun `the check is the web's, character for character`() {
        val golden = listOf(
            "DPW1:A:CMSIK2JG8000EH8XC1LCY661A" to "NEWD",
            "DPW1:P:CMSIK2JG8000EH8XC1LCY661A" to "63DP",
            "DPW1:P:CMT0PROTOTYPE0001ABC" to "5QVC",
            "DPW1:P:3F7A91C2-0B4D-4E19-9C2A-1D5E6F708A9B" to "K5T5",
            "DPW9:A:CMSIK2JG8000EH8XC1LCY661A" to "3ESN",
            "DPW2:A:CMSIK2JG8000EH8XC1LCY661A" to "8K9C",
            "DPW1:Z:CMSIK2JG8000EH8XC1LCY661A" to "VZCR",
            "DPW1:A:CMSIK2JG9000EH8XC1LCY661A" to "95WY",
            "DPW1:A:CMSIK2JG8000EH8XC1LCY661" to "T0GY",
            "DPW1:A:CMOTHER0000000000000000ZZ" to "F5K8",
            "DPW1:P:ABCDEFGH" to "62DV",
            "DPW1:A:" to "6HBE",
            "" to "S7E5",
            "DPW1:A:\u0B2A" to "8D8C",
            "\uD83D\uDE00" to "3H5R",
            "\u00E9" to "PV24",
        )
        for ((prefix, expected) in golden) {
            assertEquals("check over '$prefix'", expected, workshopCodeCheck(prefix))
        }
    }

    @Test
    fun `an unresolved code says the same thing about a missing record and a forbidden one`() {
        assertEquals("Artisan", workshopRecordTypeLabel(DwWorkshopRecordType.ARTISAN))
        assertEquals("Prototype", workshopRecordTypeLabel(DwWorkshopRecordType.PROTOTYPE))
        assertEquals(
            "No prototype in this workshop matches that tag. It may belong to another workshop, or " +
                "it may not be on this phone yet — open the workshop that made it, or find the " +
                "prototype in the list.",
            unresolvedWorkshopCodeMessage(DwWorkshopRecordType.PROTOTYPE)
        )
        assertEquals(
            "No artisan you can open matches that code. It may not exist, or it may " +
                "belong to work you do not have access to — search for the artisan by name instead.",
            unresolvedWorkshopCodeMessage(DwWorkshopRecordType.ARTISAN)
        )
        for (type in DwWorkshopRecordType.entries) {
            val message = unresolvedWorkshopCodeMessage(type).lowercase()
            for (giveaway in listOf("permission", "not allowed", "forbidden", "403", "exists")) {
                assertFalse("$type must not hint at $giveaway", message.contains(giveaway))
            }
        }
        assertEquals("Interview", workshopRecordTypeLabel(DwWorkshopRecordType.QUESTIONNAIRE))
        assertEquals("Media file", workshopRecordTypeLabel(DwWorkshopRecordType.MEDIA))
    }

    @Test
    fun `every record type has the same letter here as in the browser, and no two share one`() {
        val letters = linkedMapOf(
            DwWorkshopRecordType.ARTISAN to "A",
            DwWorkshopRecordType.CRAFT to "C",
            DwWorkshopRecordType.WORKSHOP to "W",
            DwWorkshopRecordType.PRODUCT to "D",
            DwWorkshopRecordType.PROCESS to "S",
            DwWorkshopRecordType.TOOL to "T",
            DwWorkshopRecordType.QUESTIONNAIRE to "Q",
            DwWorkshopRecordType.MEDIA to "M",
            DwWorkshopRecordType.DESIGN_WORKSHOP to "G",
            DwWorkshopRecordType.PROTOTYPE to "P",
        )

        assertEquals(letters.keys.toList(), DwWorkshopRecordType.entries.toList())

        val seen = mutableMapOf<String, DwWorkshopRecordType>()
        for ((type, letter) in letters) {
            assertEquals("$type's letter", letter, type.letter)
            assertNull("$letter is already ${seen[letter]}", seen.put(letter, type))
            assertFalse("$letter is a confusable", letter in "ILOU")

            val expected = "DPW1:$letter:CMSIK2JG8000EH8XC1LCY661A"
            assertEquals(
                "$expected:${workshopCodeCheck(expected)}",
                codeOf(encodeWorkshopCode(type, ARTISAN_ID))
            )
            assertEquals(
                DwWorkshopCodeRef(type, ARTISAN_ID),
                refOf(decodeWorkshopCode("$expected:${workshopCodeCheck(expected)}"))
            )
            assertEquals(type, DwWorkshopRecordType.ofWire(type.wire))
        }
    }

    @Test
    fun `the anti-PII gate applies to every record type, not only the two it was written for`() {
        for (type in DwWorkshopRecordType.entries) {
            for (sensitive in listOf("234567890123", "2345 6789 0123", "XXXX XXXX 9012", "VW1234567890")) {
                assertEquals(
                    "$type must refuse '$sensitive' as sensitive",
                    DwEncodeRefusal.ID_LOOKS_SENSITIVE,
                    refusalOf(encodeWorkshopCode(type, sensitive))
                )
            }
            assertEquals(DwEncodeRefusal.NO_ID, refusalOf(encodeWorkshopCode(type, null)))
        }
    }

    @Test
    fun `a row answers to both the identifiers it is known by`() {
        val synced = row("_entryId" to ARTISAN_ID, "_clientKey" to CLIENT_KEY)
        val unsynced = row("_clientKey" to CLIENT_KEY)
        assertEquals(ARTISAN_ID, workshopCodeIdForRow(synced))
        assertEquals(CLIENT_KEY, workshopCodeIdForRow(unsynced))
        assertNull(workshopCodeIdForRow(emptyMap()))
        assertEquals(CLIENT_KEY, workshopCodeIdForRow(mapOf("_entryId" to JsonNull, "_clientKey" to JsonPrimitive(CLIENT_KEY))))
        assertEquals("", workshopCodeIdForRow(row("_entryId" to "", "_clientKey" to CLIENT_KEY)))

        val tag = decodeWorkshopCode(codeOf(encodeWorkshopCode("prototype", CLIENT_KEY)))
        assertTrue(workshopCodeMatchesRow(refOf(tag)!!, synced))
        assertTrue(workshopCodeMatchesRow(refOf(tag)!!, unsynced))
        assertFalse(workshopCodeMatchesRow(refOf(tag)!!, row("_entryId" to "cmother0000000000000000zz")))
        assertFalse(workshopCodeMatchesRow(refOf(tag)!!, emptyMap()))
        assertFalse(workshopCodeMatchesRow(DwWorkshopCodeRef(DwWorkshopRecordType.ARTISAN, CLIENT_KEY), synced))
    }

    private fun row(vararg pairs: Pair<String, String>): DwDataRow =
        pairs.associate { (key, value) -> key to JsonPrimitive(value) }

    private fun codeOf(result: DwEncodeResult): String? = (result as? DwEncodeResult.Ok)?.code

    private fun refOf(result: DwDecodeResult): DwWorkshopCodeRef? = (result as? DwDecodeResult.Ok)?.ref

    private fun refusalOf(result: DwEncodeResult): DwEncodeRefusal? = (result as? DwEncodeResult.Refused)?.reason

    private fun refusalOf(result: DwDecodeResult): DwDecodeRefusal? = (result as? DwDecodeResult.Refused)?.reason

    private companion object {
        const val ARTISAN_ID = "cmsik2jg8000eh8xc1lcy661a"

        const val CLIENT_KEY = "3f7a91c2-0b4d-4e19-9c2a-1d5e6f708a9b"

        val EXPECTED_REF = DwWorkshopCodeRef(DwWorkshopRecordType.ARTISAN, ARTISAN_ID)
    }
}
