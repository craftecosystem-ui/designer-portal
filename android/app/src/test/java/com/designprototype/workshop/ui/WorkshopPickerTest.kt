package com.designprototype.workshop.ui

import com.designprototype.workshop.data.DW_LOCAL_DESIGN_WORKSHOPS
import com.designprototype.workshop.data.DesignWorkshopDto
import com.designprototype.workshop.data.DesignWorkshopPageDto
import com.designprototype.workshop.data.DwReferenceStore
import com.designprototype.workshop.data.SchemaResponse
import com.designprototype.workshop.data.WorkshopTypeOptionDto
import com.designprototype.workshop.data.dwLoadAllottedDesignWorkshops
import com.designprototype.workshop.data.dwLocalDesignWorkshopToOption
import com.designprototype.workshop.data.dwLocalStored
import com.designprototype.workshop.data.dwLocalWorkshopKey
import kotlinx.coroutines.runBlocking
import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.time.LocalDate

class WorkshopPickerTest {

    @Test
    fun `a chosen workshop comes back from the draft and no default takes its place`() {
        assertEquals("", WorkshopChoice("w1", "w1").draft())
        val chosen = WorkshopChoice("w2", "w1")
        assertEquals(chosen, WorkshopChoice("w1", "w1").restored(chosen.draft()))
        assertEquals(chosen, WorkshopChoice("", "").restored(chosen.draft()))
        val emptied = WorkshopChoice("", "").restored(WorkshopChoice("", "w1").draft())
        assertEquals(WorkshopChoice("", "w1"), emptied)
        assertFalse(emptied.takesDefault())
        assertTrue(WorkshopChoice("", "").restored("").takesDefault())
        assertEquals("starting over goes back to the opening workshop", WorkshopChoice("w1", "w1"), chosen.restored(""))

        val picker = DesignWorkshopPickerState("").apply { restoreDraft(WorkshopChoice("dw2", "").draft()) }
        assertEquals("dw2", picker.selectedId)
        assertTrue(picker.isDirty())

        val type = WorkshopTypePickerState(storedRouting = null, preferDesignWorkshops = false)
        assertEquals("", type.draft())
        type.restoreDraft("SKILL_UPGRADATION")
        assertEquals("SKILL_UPGRADATION", type.draft())
        type.restoreDraft("")
        assertFalse(type.touched)
    }

    @Test
    fun `an existing record opens on its own routing and not on the default`() {
        assertEquals(
            "a record filed under an ordinary workshop must not open a designer on the design list",
            "SKILL_UPGRADATION",
            openingWorkshopTypeKey(SEEDED, storedRouting = false, preferDesignWorkshops = true),
        )
        assertEquals(
            "a record filed under a design workshop must open on the design list for anybody",
            "DESIGN_PROTOTYPE_DEVELOPMENT",
            openingWorkshopTypeKey(SEEDED, storedRouting = true, preferDesignWorkshops = false),
        )
    }

    @Test
    fun `stored routing is read off the record's own columns`() {
        assertNull(storedWorkshopRouting(null, null))
        assertNull(storedWorkshopRouting("", "  "))
        assertEquals(false, storedWorkshopRouting("w1", null))
        assertEquals(true, storedWorkshopRouting(null, "dw1"))
        assertEquals(
            "a legacy row carrying both opens on the narrower, grant-gated link",
            true,
            storedWorkshopRouting("w1", "dw1"),
        )
    }

    @Test
    fun `a retired programme still names itself and still routes where the record is filed`() {
        val withoutDesign = SEEDED.map {
            if (it.routesToDesignWorkshop) it.copy(isActive = false) else it
        }
        val key = openingWorkshopTypeKey(withoutDesign, storedRouting = true, preferDesignWorkshops = false)
        assertEquals("DESIGN_PROTOTYPE_DEVELOPMENT", key)
        assertTrue(
            "the record's designWorkshopId would be cleared on the next save",
            routesToDesignWorkshopFor(withoutDesign, key, storedRouting = true),
        )
        val labels = workshopTypeOptions(withoutDesign, key, FLOOR).map { it.label }
        assertTrue(
            "the type box would render blank, which is how somebody repairs it by picking something " +
                "else and re-files the record",
            labels.contains("Design & Prototype Development"),
        )
    }

    @Test
    fun `a cached list fills the picker and selects nothing`() {
        withTempRoot { root ->
            val account = "picker-offline-design"
            storeDesign(
                root,
                account,
                listOf(
                    designWorkshop("dw-old", title = "Bagru block printing", startDate = "2026-08-02"),
                    designWorkshop("dw-new", title = "Chanderi weaving", startDate = "2026-09-12"),
                ),
            )
            val state = DesignWorkshopPickerState("")

            val half = runBlocking {
                dwLoadAllottedDesignWorkshops<DesignWorkshopPageDto>(
                    root = root,
                    userId = account,
                    fetch = { throw java.io.IOException("no route to host") },
                    rowsOf = { it.items },
                    isTransient = { true },
                    today = TODAY,
                    onCached = { rows, load -> state.markCached(rows, load) },
                )
            }
            if (half.page == null) state.markFailed(transient = !half.load.online)

            assertEquals(listOf("dw-old", "dw-new"), state.workshops.map { it.id })
            assertEquals(RegisterSource.CACHED, state.cached.source)
            assertEquals("a cached row was pre-selected onto a record nobody looked at", "", state.selectedId)
            assertFalse("the cache marked a pristine form as edited", state.isDirty())
            assertTrue(listIsAnswerable(designWorkshopOptions(state.workshops)))
        }
    }

    private val LENIENT_JSON = Json { ignoreUnknownKeys = true; isLenient = true }

    private val TODAY: LocalDate = LocalDate.parse("2026-09-16")

    private fun withTempRoot(block: (File) -> Unit) {
        val root = java.nio.file.Files.createTempDirectory("workshop-picker-cache").toFile()
        try {
            block(root)
        } finally {
            root.deleteRecursively()
        }
    }

    private fun designWorkshop(
        id: String,
        title: String = "Design workshop",
        startDate: String? = null,
        endDate: String? = "2026-12-01",
    ) = DesignWorkshopDto(
        id = id,
        title = title,
        status = "IN_PROGRESS",
        startDate = startDate,
        endDate = endDate,
    )

    private fun storeDesign(root: File, userId: String, rows: List<DesignWorkshopDto>) = runBlocking {
        DwReferenceStore.store(
            root,
            dwLocalWorkshopKey(DW_LOCAL_DESIGN_WORKSHOPS, userId),
            dwLocalStored(DW_LOCAL_DESIGN_WORKSHOPS, rows.map(::dwLocalDesignWorkshopToOption)),
        )
    }

    private val FLOOR: List<WorkshopTypeOptionDto> by lazy {
        val asset = repoFile(
            "app/src/main/assets/design-workshop-schema.json",
            "android/app/src/main/assets/design-workshop-schema.json",
        ).readText(Charsets.UTF_8)
        val schema = LENIENT_JSON.decodeFromString(SchemaResponse.serializer(), asset)
        workshopTypeFloor(schema)
    }

    private val SEEDED: List<WorkshopTypeOptionDto> get() = FLOOR

    private fun repoFile(vararg relative: String): File {
        var dir: File? = File(".").absoluteFile
        while (dir != null) {
            for (path in relative) {
                val candidate = File(dir, path)
                if (candidate.isFile) return candidate
            }
            dir = dir.parentFile
        }
        throw AssertionError("none of ${relative.toList()} found from ${File(".").absolutePath}")
    }
}
