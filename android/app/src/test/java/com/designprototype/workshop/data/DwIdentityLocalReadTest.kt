package com.designprototype.workshop.data

import com.designprototype.workshop.ui.designworkshop.DwIdentityKind
import com.designprototype.workshop.ui.designworkshop.DwIdentitySource
import com.designprototype.workshop.ui.designworkshop.identityChoices
import com.designprototype.workshop.ui.designworkshop.nothingFoundOffline
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Test

class DwIdentityLocalReadTest {

    private fun deviceRead(vararg aadhaar: String) =
        IdentityCardText.IdentityCardReading(aadhaar = aadhaar.toList())

    @Test
    fun `the on-device path refuses a bad checksum exactly as the server path does`() {
        val local = identityChoices(deviceRead("234567890123"), DwIdentityKind.AADHAAR)
        assertEquals(0, local.size)

        val server = identityChoices(
            aadhaar = listOf(DwIdentityCandidateDto(value = "234567890123", kind = "AADHAAR")),
            pehchan = emptyList(),
            kind = DwIdentityKind.AADHAAR,
        )
        assertEquals(0, server.size)
    }

    @Test
    fun `both readers normalise the same number to the same string`() {
        val local = identityChoices(deviceRead("2345 6789 0124"), DwIdentityKind.AADHAAR)
        val server = identityChoices(
            aadhaar = listOf(DwIdentityCandidateDto(value = "2345-6789-0124", kind = "AADHAAR")),
            pehchan = emptyList(),
            kind = DwIdentityKind.AADHAAR,
        )
        assertEquals("234567890124", local.single().value)
        assertEquals(local.single().value, server.single().value)
    }

    @Test
    fun `an unlabelled proposal is dropped rather than validated by guesswork`() {
        val choices = identityChoices(
            proposals = listOf(
                com.designprototype.workshop.ui.designworkshop.DwIdentityProposal(
                    value = "234567890124",
                    kind = DwIdentityKind.ANY,
                    confidence = null,
                )
            ),
            kind = DwIdentityKind.ANY,
            source = DwIdentitySource.ON_DEVICE,
        )
        assertEquals(0, choices.size)
    }

    @Test
    fun `no offline refusal ever contains an identity number`() {
        val messages = listOf(
            nothingFoundOffline(DwIdentityKind.AADHAAR, readableOnDevice = true, rejected = 0),
            nothingFoundOffline(DwIdentityKind.AADHAAR, readableOnDevice = true, rejected = 3),
            nothingFoundOffline(DwIdentityKind.ANY, readableOnDevice = true, rejected = 0),
            nothingFoundOffline(DwIdentityKind.PEHCHAN, readableOnDevice = false, rejected = 0),
        )
        messages.forEach { message ->
            assertFalse(message, Regex("[0-9]{4,}").containsMatchIn(message))
        }
    }
}
