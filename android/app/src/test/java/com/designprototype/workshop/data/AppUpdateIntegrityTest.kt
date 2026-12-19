package com.designprototype.workshop.data

import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import java.io.File

class AppUpdateIntegrityTest {

    private lateinit var root: File

    @Before
    fun setUp() {
        root = java.nio.file.Files.createTempDirectory("dw-apk-integrity-test").toFile()
    }

    @After
    fun tearDown() {
        root.deleteRecursively()
    }

    private fun apk(name: String, bytes: Int): File =
        File(root, name).apply { writeBytes(ByteArray(bytes)) }

    private val sha256Of8192Zeros = "9f1dcbc35c350d6027f98be0f5c8b43b42ca52b7604459c0c42be3aa88913d47"

    @Test
    fun `a short download is deleted and reported with the message that offers a retry`() {
        val file = apk("design-workshop-v1001017.apk", bytes = 4_096)

        val thrown = runCatching {
            dwRequireWholeApk(file, expectedBytes = 66_704_870L, expectedSha256 = sha256Of8192Zeros)
        }.exceptionOrNull()

        assertEquals(DW_UPDATE_DOWNLOAD_RETRY_MESSAGE, thrown?.message)
        assertFalse("the truncated file is still on the disk", file.exists())
    }

    @Test
    fun `a whole download with the published digest is returned untouched`() {
        val file = apk("whole.apk", bytes = 8_192)
        val returned = dwRequireWholeApk(file, expectedBytes = 8_192L, expectedSha256 = sha256Of8192Zeros.uppercase())

        assertEquals(file, returned)
        assertTrue(returned.exists())
    }

    @Test
    fun `a download of the right size but another digest is deleted`() {
        val file = apk("tampered.apk", bytes = 8_192).also { it.writeBytes(ByteArray(8_192) { 1 }) }

        val thrown = runCatching {
            dwRequireWholeApk(file, expectedBytes = 8_192L, expectedSha256 = sha256Of8192Zeros)
        }.exceptionOrNull()

        assertEquals(DW_UPDATE_DOWNLOAD_RETRY_MESSAGE, thrown?.message)
        assertFalse(file.exists())
    }

    @Test
    fun `a release with no declared size or digest is refused`() {
        val noSize = apk("nosize.apk", bytes = 8_192)
        assertTrue(runCatching { dwRequireWholeApk(noSize, null, sha256Of8192Zeros) }.isFailure)
        val noDigest = apk("nodigest.apk", bytes = 8_192)
        assertTrue(runCatching { dwRequireWholeApk(noDigest, 8_192L, null) }.isFailure)
        assertFalse(noSize.exists())
        assertFalse(noDigest.exists())
    }

    @Test
    fun `an archive is accepted only for this package, newer, with the installed certificate`() {
        val cert = setOf("aa")
        assertTrue(dwUpdateMatchesInstalled("p.app", 6L, cert, "p.app", 5L, cert))
        assertFalse(dwUpdateMatchesInstalled("p.other", 6L, cert, "p.app", 5L, cert))
        assertFalse(dwUpdateMatchesInstalled("p.app", 5L, cert, "p.app", 5L, cert))
        assertFalse(dwUpdateMatchesInstalled("p.app", 6L, setOf("bb"), "p.app", 5L, cert))
        assertFalse(dwUpdateMatchesInstalled("p.app", 6L, emptySet(), "p.app", 5L, emptySet()))
    }
}
