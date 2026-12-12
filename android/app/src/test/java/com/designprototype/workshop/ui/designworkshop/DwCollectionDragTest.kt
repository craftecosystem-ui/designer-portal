package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.data.dwMoveTo
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class DwCollectionDragTest {

    @Test
    fun `a move means the same thing as it does on the ranking list, for every pair`() {
        for (size in 0..6) {
            val order = (0 until size).map { "row-$it" }
            for (from in -2..size + 1) {
                for (to in -2..size + 1) {
                    assertEquals(
                        "dwMovedTo and dwMoveTo disagree at size=$size from=$from to=$to — the " +
                            "arrows and the grip would then write different arrangements, and the " +
                            "one that reached the report would depend on which control was used",
                        dwMoveTo(order, from, to),
                        dwMovedTo(order, from, to),
                    )
                }
            }
        }
    }

    @Test
    fun `moving across the list carries the rows between along, rather than swapping two`() {
        val rows = listOf("a", "b", "c", "d", "e")
        assertEquals(listOf("b", "c", "d", "a", "e"), dwMovedTo(rows, 0, 3))
        assertNotEquals(listOf("d", "b", "c", "a", "e"), dwMovedTo(rows, 0, 3))
    }
}
