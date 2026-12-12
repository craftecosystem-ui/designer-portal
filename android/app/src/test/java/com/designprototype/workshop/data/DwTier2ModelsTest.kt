package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DwTier2ModelsTest {

    private val mib = 1024L * 1024L

    private val fleetHandset = DwDeviceMeasurement(
        totalRamBytes = 5_789_032L * 1024L,
        availableRamBytes = 1_285_164L * 1024L,
        lowRamDevice = false,
        freeStorageBytes = 39_034_012L * 1024L,
        abis = listOf("arm64-v8a", "armeabi-v7a", "armeabi"),
    )

    private val thirtyTwoBitOnly = fleetHandset.copy(abis = listOf("armeabi-v7a", "armeabi"))

    private val roomy = DwDeviceMeasurement(
        totalRamBytes = 12_000L * mib,
        availableRamBytes = 8_000L * mib,
        lowRamDevice = false,
        freeStorageBytes = 80_000L * mib,
        abis = listOf("arm64-v8a"),
    )

    @Test
    fun `a download is offered exactly where the fit allows it, with a connection, and the runtime in the APK`() {
        assertTrue("LiteRT-LM is in this APK", DW_TIER2_RUNTIME_PRESENT)
        listOf(fleetHandset, roomy, thirtyTwoBitOnly, DwDeviceMeasurement()).forEach { device ->
            dwModelChoices(DW_TIER2_PLANS, device, tier = DwAiTier.TIER_2).forEach { choice ->
                DwConnection.entries.forEach { connection ->
                    assertEquals(
                        "${choice.plan.modelId} on $connection: the gate is the fit verdict and a " +
                            "connection, nothing else",
                        dwTier2Eligible(choice) && connection != DwConnection.NONE,
                        dwTier2InstallMayBeOffered(choice, connection)
                    )
                }
            }
        }
        dwModelChoices(DW_TIER2_PLANS, thirtyTwoBitOnly, tier = DwAiTier.TIER_2).forEach { choice ->
            assertFalse(dwTier2InstallMayBeOffered(choice, DwConnection.UNMETERED))
        }
        val comfortable = dwModelChoices(DW_TIER2_PLANS, roomy, tier = DwAiTier.TIER_2).first()
        assertFalse(dwTier2InstallMayBeOffered(comfortable, DwConnection.UNMETERED, runtimePresent = false))
    }

    @Test
    fun `a file is verified by size AND digest, whichever cable it arrived on`() {
        val pinned = DW_TIER2_ARTIFACTS.first { it.modelId == "gemma-4-E2B-it.litertlm" }
        assertEquals(
            DwTier2FileVerdict.VERIFIED,
            dwTier2VerifyFile(pinned.modelId, pinned.bytes, pinned.sha256)
        )
        assertEquals(
            "case is a spelling of a digest, not a difference in bytes",
            DwTier2FileVerdict.VERIFIED,
            dwTier2VerifyFile(pinned.modelId, pinned.bytes, pinned.sha256.uppercase())
        )
        assertEquals(
            DwTier2FileVerdict.ABSENT,
            dwTier2VerifyFile(pinned.modelId, null, null)
        )
        assertEquals(
            DwTier2FileVerdict.WRONG_SIZE,
            dwTier2VerifyFile(pinned.modelId, pinned.bytes - 1L, pinned.sha256)
        )
        assertEquals(
            "the same length with different bytes is the substitution that matters",
            DwTier2FileVerdict.WRONG_DIGEST,
            dwTier2VerifyFile(pinned.modelId, pinned.bytes, "0".repeat(64))
        )
        assertEquals(
            "a present file with no digest taken is NOT a pass — hashing is not optional",
            DwTier2FileVerdict.WRONG_DIGEST,
            dwTier2VerifyFile(pinned.modelId, pinned.bytes, null)
        )
        assertEquals(
            DwTier2FileVerdict.NOT_PINNED,
            dwTier2VerifyFile("something-nobody-published.litertlm", 1L, "a".repeat(64))
        )
    }

    @Test
    fun `every artifact refuses to exist without a digest, a size and a repository`() {
        val good = DW_TIER2_ARTIFACTS.first()
        listOf(
            { good.copy(sha256 = "") },
            { good.copy(sha256 = "not-a-digest") },
            { good.copy(bytes = 0L) },
            { good.copy(repo = "") },
            { good.copy(fileName = "../databases/workshop.db") },
            { good.copy(digestProvenance = " ") },
        ).forEach { build ->
            val thrown = runCatching { build() }.exceptionOrNull()
            assertTrue(
                "a Tier 2 artifact must not be constructible without its evidence: got $thrown",
                thrown is IllegalArgumentException
            )
        }
    }

    @Test
    fun `the two artifacts are ungated, measured here, and fetched from a URL pinned to a revision`() {
        assertEquals(2, DW_TIER2_ARTIFACTS.size)
        DW_TIER2_ARTIFACTS.forEach { artifact ->
            assertTrue(artifact.repo.startsWith("litert-community/"))
            assertFalse(artifact.needsUpstreamApproval)
            assertTrue(artifact.digestProvenance.startsWith("MEASURED"))
            assertTrue(
                "the URL is the artifact's own repository, at a 40-hex revision, ending in its file name",
                Regex("^https://huggingface\\.co/${Regex.escape(artifact.repo)}/resolve/[0-9a-f]{40}/" +
                    Regex.escape(artifact.fileName) + "$").matches(artifact.url)
            )
        }
        val good = DW_TIER2_ARTIFACTS.first()
        listOf(
            { good.copy(url = "http://huggingface.co/x/resolve/main/${good.fileName}") },
            { good.copy(url = "https://example.test/${good.fileName}") },
        ).forEach { build ->
            assertTrue(runCatching { build() }.exceptionOrNull() is IllegalArgumentException)
        }
    }
}
