package com.designprototype.workshop.data

import com.designprototype.workshop.ui.RegisterLoad
import com.designprototype.workshop.ui.RegisterSource
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.runBlocking
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import java.io.File
import java.time.LocalDate

class DwLocalWorkshopsTest {

    private lateinit var root: File

    @Before
    fun setUp() {
        root = java.nio.file.Files.createTempDirectory("dw-local-workshops-test").toFile()
    }

    @After
    fun tearDown() {
        root.deleteRecursively()
    }

    private val today: LocalDate = LocalDate.parse("2026-09-16")

    private fun fieldWorkshop(
        id: String,
        title: String = "Chanderi weaving visit",
        type: String = "OTHER",
        place: String = "Chanderi",
        date: String? = null,
        startDate: String? = null,
        endDate: String? = null,
        createdAt: String? = null,
    ) = WorkshopDetailDto(
        id = id,
        title = title,
        workshopType = type,
        place = place,
        date = date,
        startDate = startDate,
        endDate = endDate,
        createdAt = createdAt,
    )

    private fun designWorkshop(
        id: String,
        title: String = "Bidriware design & prototype",
        status: String = "IN_PROGRESS",
        startDate: String? = null,
        endDate: String? = null,
        craftName: String? = null,
        clusterName: String? = null,
        state: String? = null,
        createdAt: String? = null,
    ) = DesignWorkshopDto(
        id = id,
        title = title,
        status = status,
        craftName = craftName,
        clusterName = clusterName,
        state = state,
        startDate = startDate,
        endDate = endDate,
        createdAt = createdAt,
    )

    private fun storeField(userId: String, rows: List<WorkshopDetailDto>) = runBlocking {
        DwReferenceStore.store(
            root,
            dwLocalWorkshopKey(DW_LOCAL_FIELD_WORKSHOPS, userId),
            dwLocalStored(DW_LOCAL_FIELD_WORKSHOPS, rows.map(::dwLocalFieldWorkshopToOption)),
        )
    }

    private fun storeDesign(userId: String, rows: List<DesignWorkshopDto>) = runBlocking {
        DwReferenceStore.store(
            root,
            dwLocalWorkshopKey(DW_LOCAL_DESIGN_WORKSHOPS, userId),
            dwLocalStored(DW_LOCAL_DESIGN_WORKSHOPS, rows.map(::dwLocalDesignWorkshopToOption)),
        )
    }

    private fun read(userId: String, on: LocalDate = today) =
        runBlocking { dwCachedAllottedWorkshops(root, userId, on) }

    @Test
    fun `one designer's allotment is never offered to the colleague sharing the handset`() {
        storeField("user-alice", listOf(fieldWorkshop("ws-alice", endDate = "2026-12-01")))
        storeDesign("user-alice", listOf(designWorkshop("dw-alice")))

        val bob = read("user-bob")
        assertEquals(emptyList<String>(), bob.fieldWorkshops.map { it.id })
        assertEquals(emptyList<String>(), bob.designWorkshops.map { it.id })
        assertEquals(RegisterSource.NONE, bob.fieldLoad.source)
        assertEquals(RegisterSource.NONE, bob.designLoad.source)

        assertEquals(listOf("ws-alice"), read("user-alice").fieldWorkshops.map { it.id })
    }

    @Test
    fun `an answer of none retires the rows the designer no longer holds`() {
        val account = "user-revoked"
        storeField(account, listOf(fieldWorkshop("ws-was-mine", endDate = "2026-12-01")))
        val key = dwLocalWorkshopKey(DW_LOCAL_FIELD_WORKSHOPS, account)

        val refused = runBlocking {
            DwReferenceStore.store(root, key, DwReferenceList(model = DW_LOCAL_FIELD_WORKSHOPS, items = emptyList()))
        }
        assertEquals("the store no longer refuses an empty write; this test is measuring nothing", 1, refused.items.size)
        assertEquals(listOf("ws-was-mine"), read(account).fieldWorkshops.map { it.id })

        storeField(account, emptyList())

        val answer = read(account)
        assertEquals(emptyList<String>(), answer.fieldWorkshops.map { it.id })
        assertEquals(RegisterSource.CACHED, answer.fieldLoad.source)
    }

    private class Offered<T> {
        var rows: List<T> = emptyList()
        var load: RegisterLoad = RegisterLoad()
        var calls: Int = 0

        fun take(offered: List<T>, provenance: RegisterLoad) {
            rows = offered
            load = provenance
            calls++
        }
    }

    private fun deadNetwork(): Nothing = throw java.io.IOException("no route to host")

    @Test
    fun `a failed read is answered from the device's own copy, with the date that came with it`() {
        val account = "user-reader-no-signal"
        storeField(
            account,
            listOf(
                fieldWorkshop("ws-bagru", title = "Bagru block printing", startDate = "2026-09-01", endDate = "2026-12-01"),
                fieldWorkshop("ws-chanderi", title = "Chanderi weaving", startDate = "2026-09-14", endDate = "2026-12-01"),
            ),
        )
        val offered = Offered<WorkshopDetailDto>()

        val half = runBlocking {
            dwLoadAllottedFieldWorkshops<PageResponse<WorkshopDetailDto>>(
                root = root,
                userId = account,
                fetch = { deadNetwork() },
                rowsOf = { it.items },
                isTransient = { true },
                today = today,
                onCached = offered::take,
            )
        }

        assertEquals("the cached rows were never offered", 1, offered.calls)
        assertEquals(listOf("ws-bagru", "ws-chanderi"), offered.rows.map { it.id })
        assertEquals(RegisterSource.CACHED, offered.load.source)
        assertTrue(
            "the date that makes the cached sentence sayable is missing",
            !offered.load.fetchedAt.isNullOrBlank(),
        )
        assertNull(half.page)
        assertEquals(listOf("ws-bagru", "ws-chanderi"), half.rows.map { it.id })
        assertEquals(RegisterSource.CACHED, half.load.source)
    }

    @Test
    fun `an answered read replaces the cached rows and the file, even when it is shorter`() {
        val account = "user-reader-revoked"
        storeField(
            account,
            listOf(
                fieldWorkshop("ws-kept", endDate = "2026-12-01"),
                fieldWorkshop("ws-revoked", endDate = "2026-12-01"),
            ),
        )
        val page = PageResponse(
            items = listOf(fieldWorkshop("ws-kept", endDate = "2026-12-01")),
            total = 1,
            page = 1,
            pageSize = 100,
            pages = 1,
        )

        val half = runBlocking {
            dwLoadAllottedFieldWorkshops(
                root = root,
                userId = account,
                fetch = { page },
                rowsOf = { it.items },
                isTransient = { true },
                today = today,
            )
        }

        assertEquals(listOf("ws-kept"), half.page?.items?.map { it.id })
        assertEquals(listOf("ws-kept"), half.rows.map { it.id })
        assertEquals(RegisterSource.LIVE, half.load.source)
        assertEquals(listOf("ws-kept"), read(account).fieldWorkshops.map { it.id })
    }

    @Test
    fun `a cancelled load is rethrown and leaves the cached file exactly as it was`() {
        val account = "user-reader-cancelled"
        storeField(account, listOf(fieldWorkshop("ws-kept", endDate = "2026-12-01")))

        var thrown: Throwable? = null
        try {
            runBlocking {
                dwLoadAllottedFieldWorkshops<PageResponse<WorkshopDetailDto>>(
                    root = root,
                    userId = account,
                    fetch = { throw CancellationException("left the screen") },
                    rowsOf = { it.items },
                    isTransient = { true },
                    today = today,
                )
            }
        } catch (error: CancellationException) {
            thrown = error
        }

        assertTrue("a cancelled load was swallowed and reported as a failure", thrown is CancellationException)
        assertEquals(listOf("ws-kept"), read(account).fieldWorkshops.map { it.id })
    }

    @Test
    fun `a blank account reads nothing, writes nothing, and still asks`() {
        val offered = Offered<WorkshopDetailDto>()
        var asked = 0
        val page = PageResponse(
            items = listOf(fieldWorkshop("ws-somebody-else", endDate = "2026-12-01")),
            total = 1,
            page = 1,
            pageSize = 100,
            pages = 1,
        )

        val half = runBlocking {
            dwLoadAllottedFieldWorkshops(
                root = root,
                userId = "",
                fetch = { asked++; page },
                rowsOf = { it.items },
                isTransient = { true },
                today = today,
                onCached = offered::take,
            )
        }

        assertEquals("a signed-out load was answered off somebody's disk", 0, offered.calls)
        assertEquals(1, asked)
        assertEquals(listOf("ws-somebody-else"), half.page?.items?.map { it.id })
        assertEquals(emptyList<String>(), read("").fieldWorkshops.map { it.id })
    }
}
