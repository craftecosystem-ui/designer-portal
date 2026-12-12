package com.designprototype.workshop.explorer

import com.designprototype.workshop.explorer.data.ExplorerBusy
import com.designprototype.workshop.explorer.data.ExplorerBusyException
import com.designprototype.workshop.explorer.data.ExplorerBytes
import com.designprototype.workshop.explorer.data.ExplorerCache
import com.designprototype.workshop.explorer.data.ExplorerDownloads
import com.designprototype.workshop.explorer.data.ExplorerJob
import com.designprototype.workshop.explorer.data.ExplorerJobState
import com.designprototype.workshop.explorer.data.ExplorerJobStore
import com.designprototype.workshop.explorer.data.ExplorerKind
import com.designprototype.workshop.explorer.data.ExplorerPaths
import com.designprototype.workshop.explorer.data.ExplorerRequest
import com.designprototype.workshop.explorer.data.ExplorerSize
import com.designprototype.workshop.explorer.data.ExplorerSniff
import com.designprototype.workshop.explorer.data.ExplorerStats
import com.designprototype.workshop.explorer.data.ExplorerText
import com.designprototype.workshop.explorer.data.ExplorerTransfer
import com.designprototype.workshop.explorer.data.ExplorerTree
import com.designprototype.workshop.explorer.data.ExplorerTypeStats
import com.designprototype.workshop.explorer.data.ExplorerZipNames
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.File

class ExplorerPartsTest {
    @get:Rule val temp = TemporaryFolder()

    @Test fun `signing out leaves no saved copies, scratch files, previews or download list behind`() {
        val files = temp.newFolder("files")
        val cache = temp.newFolder("cache")
        val saved = ExplorerCache(File(files, ExplorerCache.DIR), "user-1")
        saved.write(ExplorerCache.key("by-workshop", null), ExplorerTree(path = "by-workshop"))
        File(cache, "${ExplorerDownloads.WORK_DIR}/job-1").apply { mkdirs() }.resolve("part.bin").writeText("x")
        File(cache, ExplorerDownloads.PREVIEW_DIR).apply { mkdirs() }.resolve("m1.pdf").writeText("x")
        val other = File(cache, "updates").apply { mkdirs() }
        val store = ExplorerJobStore(File(files, "${ExplorerDownloads.WORK_DIR}/jobs.json"))
        store.put(ExplorerJob(id = "j", request = ExplorerRequest(title = "Kamla's folder", fileName = "Kamla.zip"), createdAt = 1))
        ExplorerDownloads.forgetFiles(files, cache)
        store.clear()
        assertTrue(!File(files, ExplorerCache.DIR).exists())
        assertTrue(!File(cache, ExplorerDownloads.WORK_DIR).exists())
        assertTrue(!File(cache, ExplorerDownloads.PREVIEW_DIR).exists())
        assertTrue(other.isDirectory)
        assertNull(saved.read(ExplorerCache.key("by-workshop", null)))
        assertTrue(store.jobs.value.isEmpty())
        assertTrue(ExplorerJobStore(File(files, "${ExplorerDownloads.WORK_DIR}/jobs.json")).jobs.value.isEmpty())
    }

    @Test fun `one person's saved copy is not another's`() {
        val root = temp.newFolder()
        ExplorerCache(root, "u1").write("k", ExplorerTree(path = "mine"))
        assertNull(ExplorerCache(root, "u2").read("k"))
        assertEquals("mine", ExplorerCache(root, "u1").read("k")?.tree?.path)
    }

    @Test fun `file names come from content disposition, star form first`() {
        assertEquals("a b.zip", ExplorerTransfer.dispositionName("attachment; filename=\"x.zip\"; filename*=UTF-8''a%20b.zip"))
        assertEquals("x.zip", ExplorerTransfer.dispositionName("attachment; filename=\"x.zip\""))
        assertEquals("y.xlsx", ExplorerTransfer.dispositionName("attachment; filename=../../y.xlsx"))
        assertNull(ExplorerTransfer.dispositionName(null))
    }

    @Test fun `zip names are unique and safe`() {
        val names = ExplorerZipNames()
        assertEquals("a/b.txt", names.claim("a/../b.txt".replace("../", "")))
        assertEquals("a/b_2.txt", names.claim("a/b.txt"))
        assertEquals("c/d-.txt", names.claim("c/d:.txt"))
    }

    @QFeature("X6")
    @Test fun `table cells read as text and a csv names its sheet`() {
        val sheet = com.designprototype.workshop.explorer.data.ExplorerJson.decodeFromString(
            com.designprototype.workshop.explorer.data.ExplorerReport.serializer(),
            """{"sheets":[{"name":"Artisans","columns":["Name","Age"],"rows":[["Giriraj",54,null,{"a":"x"},["p","q"]]],"totalRows":120,"matchedRows":1}]}""",
        ).sheets.single()
        assertEquals(listOf("Name", "Age"), sheet.headers)
        assertEquals(listOf("Giriraj", "54", "", "x", "p, q"), sheet.rows.single().map { com.designprototype.workshop.explorer.data.ExplorerCells.text(it) })
        assertEquals("1 of 120 rows match", ExplorerText.matches(sheet.matchedRows!!, sheet.totalRows!!))
        assertEquals("/api/data/report?format=csv&sheet=Artisans&path=w", ExplorerPaths.reportCsv("w", "Artisans"))
    }
}
