package com.designprototype.workshop.ui

import com.designprototype.workshop.UnsavedGuard
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DiscardDropsDraftTest {

    @Test
    fun `discard drops the registered draft and then forgets the form`() {
        val guard = UnsavedGuard()
        var dropped = 0
        guard.dirty = true
        guard.onSave = {}
        guard.onDiscard = { dropped++ }

        guard.discard()

        assertEquals(1, dropped)
        assertFalse(guard.dirty)
        assertNull(guard.onSave)
        assertNull(guard.onDiscard)
    }

    @Test
    fun `leaving without a prompt does not drop the draft`() {
        val guard = UnsavedGuard()
        var dropped = 0
        guard.onDiscard = { dropped++ }

        guard.clear()

        assertEquals(0, dropped)
    }

    private val typed = mapOf("name" to "Ramesh", "place" to "Kutch")

    @Test
    fun `an open gate lets every write through`() {
        val gate = DraftDiscardGate()
        assertTrue(gate.admits(typed))
        assertTrue(gate.admits(typed))
    }

    @Test
    fun `after discard the flush with the same typing writes nothing`() {
        val gate = DraftDiscardGate()
        gate.close()

        assertFalse(gate.admits(typed))
        assertFalse(gate.admits(typed))
        assertTrue(gate.isClosed)
    }

    @Test
    fun `typing something new after a save is protected again`() {
        val gate = DraftDiscardGate()
        gate.close()
        assertFalse(gate.admits(emptyMap()))

        assertTrue(gate.admits(mapOf("name" to "Next artisan")))
        assertFalse(gate.isClosed)
    }
}
