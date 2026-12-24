package com.designprototype.workshop.data

import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.async
import kotlinx.coroutines.awaitAll
import kotlinx.coroutines.cancel
import kotlinx.coroutines.runBlocking
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Test

class CoalescedLoaderTest {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Default)

    @After
    fun tearDown() = scope.cancel()

    private fun loadAll(loader: CoalescedLoader<String>, keys: List<String>): List<String?> = runBlocking {
        keys.map { key -> async { loader.load(key) } }.awaitAll()
    }

    @Test
    fun `lookups asked together travel as ONE batch and each caller gets its own answer`() {
        val batches = mutableListOf<List<String>>()
        val singles = mutableListOf<String>()
        val loader = CoalescedLoader(
            scope = scope,
            maxBatch = 50,
            fetchBatch = { keys -> synchronized(batches) { batches.add(keys) }; keys.filter { it != "gone" }.associateWith { "row-$it" } },
            fetchOne = { key -> synchronized(singles) { singles.add(key) }; "single-$key" }
        )
        val answers = loadAll(loader, listOf("a", "b", "a", "gone", "c"))
        assertEquals(listOf("row-a", "row-b", "row-a", null, "row-c"), answers)
        assertEquals(1, batches.size)
        assertEquals(listOf("a", "b", "gone", "c"), batches.single())
        assertEquals(emptyList<String>(), singles)
    }
}
