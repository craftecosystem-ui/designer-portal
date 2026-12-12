package com.designprototype.workshop.ui.designworkshop

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.nio.file.Files

class DwDocumentCacheTest {

    @Test
    fun `two media ids never share a cache name`() {
        val first = dwDocCacheName("cku1replacedcv0000000000")
        val second = dwDocCacheName("cku2correctedcv000000000")
        assertNotEquals(first, second)
    }

    @Test
    fun `a hostile id cannot escape the cache directory`() {
        val cache = dir()
        listOf("../../etc/passwd", "a/b/c", "..", "", "   ", "\\windows\\system32").forEach { id ->
            val name = dwDocCacheName(id)
            assertFalse("separator survived for '$id': $name", name.contains('/'))
            assertFalse("separator survived for '$id': $name", name.contains('\\'))
            assertFalse("traversal survived for '$id': $name", name.contains(".."))
            assertTrue("empty name for '$id'", name.isNotBlank())
            assertEquals(
                "'$id' resolved outside the cache directory",
                cache.canonicalPath,
                cache.resolve(name).parentFile?.canonicalPath,
            )
        }
    }

    private fun dir(): File = Files.createTempDirectory("dw-doc-preview-test").toFile()
}
