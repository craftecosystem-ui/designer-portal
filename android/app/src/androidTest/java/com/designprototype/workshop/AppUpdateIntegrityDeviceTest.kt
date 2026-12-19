package com.designprototype.workshop

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.designprototype.workshop.data.DW_UPDATE_REFUSED_MESSAGE
import com.designprototype.workshop.data.SIGNING_FLAG
import com.designprototype.workshop.data.certDigests
import com.designprototype.workshop.data.dwRequireOwnSignedApk
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File
import java.nio.file.Files
import java.nio.file.StandardCopyOption

@RunWith(AndroidJUnit4::class)
class AppUpdateIntegrityDeviceTest {

    private val context = InstrumentationRegistry.getInstrumentation().targetContext

    @Test
    fun theArchiveReadYieldsTheSignersOfTheInstalledPackage() {
        val manager = context.packageManager
        val archive = manager.getPackageArchiveInfo(context.applicationInfo.sourceDir, SIGNING_FLAG)
        val installed = manager.getPackageInfo(context.packageName, SIGNING_FLAG)

        assertNotNull(archive)
        val archiveDigests = certDigests(archive)
        assertTrue(archiveDigests.isNotEmpty())
        assertEquals(certDigests(installed), archiveDigests)
    }

    @Test
    fun theInstalledApkIsRefusedOnlyForNotBeingNewerAndLeavesNoCopyBehind() {
        val copy = File(context.cacheDir, "update-copy.apk")
        Files.copy(File(context.applicationInfo.sourceDir).toPath(), copy.toPath(), StandardCopyOption.REPLACE_EXISTING)
        val manager = context.packageManager
        val archive = manager.getPackageArchiveInfo(copy.path, SIGNING_FLAG)
        assertEquals(context.packageName, archive?.packageName)
        assertTrue(certDigests(archive).isNotEmpty())

        try {
            dwRequireOwnSignedApk(context, copy)
            fail("an APK no newer than the installed one must be refused")
        } catch (refused: IllegalStateException) {
            assertEquals(DW_UPDATE_REFUSED_MESSAGE, refused.message)
        }
        assertFalse(copy.exists())
    }

    @Test
    fun aFileThatIsNotAnApkIsRefused() {
        val junk = File(context.cacheDir, "update-junk.apk")
        junk.writeText("not an apk")

        try {
            dwRequireOwnSignedApk(context, junk)
            fail("a file that is not an APK must be refused")
        } catch (refused: IllegalStateException) {
            assertEquals(DW_UPDATE_REFUSED_MESSAGE, refused.message)
        }
        assertFalse(junk.exists())
    }
}
