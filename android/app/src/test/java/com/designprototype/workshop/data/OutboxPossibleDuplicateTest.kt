package com.designprototype.workshop.data

import com.designprototype.workshop.ui.RecordOpen
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class OutboxPossibleDuplicateTest {
    private val holdBody = """
        {"detail":{"code":"artisan_possible_duplicate","message":"This may be Giriraj Prasaad (Bhuj), already recorded.",
         "candidates":[{"artisan":{"id":"a1","name":"Giriraj Prasaad","place":"Bhuj","craft":"Ajrakh","birthYear":1971},
           "score":0.86,"band":"LIKELY","reasons":[{"code":"NAME","label":"Names 92% alike"}]},
          {"artisan":{"id":"a2","name":"G. Prasad","place":"Anjar"},"score":0.62,"band":"POSSIBLE","reasons":[]}],
         "existingArtisan":{"id":"a1","name":"Giriraj Prasaad","place":"Bhuj","craft":"Ajrakh"}}}
    """.trimIndent()

    private fun entry(
        candidates: List<OutboxDuplicateCandidate> = emptyList(),
        payload: String = """{"name":"Giriraj Prasad","place":"Bhuj","duplicateAcknowledged":[]}""",
    ) = PendingEntry(
        id = "e1",
        type = "artisan",
        payloadJson = payload,
        label = "Giriraj Prasad",
        createdAt = "2026-10-18T00:00:00Z",
        failure = if (candidates.isEmpty()) null else PossibleDuplicates.traySentence(candidates),
        duplicateCandidates = candidates,
    )

    @Test
    fun the_hold_is_read_from_its_code_and_nothing_else_is() {
        val held = PossibleDuplicates.heldCandidates(409, holdBody)
        assertNotNull(held)
        assertEquals(listOf("a1", "a2"), held!!.map { it.artisan.id })
        assertEquals("Names 92% alike", held[0].reasons.single().label)
        val clash = """{"detail":{"code":"artisan_identity_conflict","message":"x"}}"""
        assertNull(PossibleDuplicates.heldCandidates(409, clash))
        assertNull(PossibleDuplicates.heldCandidates(422, holdBody))
        assertNull(PossibleDuplicates.heldCandidates(409, "not json"))
    }

    @Test
    fun same_person_points_the_entry_at_the_existing_record_and_creates_nothing() {
        val held = entry(listOf(OutboxDuplicateCandidate("a1", "Giriraj Prasaad", "Bhuj")))
        assertTrue(samePersonAllowed(held, "a1"))
        assertFalse(samePersonAllowed(held, "someone-else"))
        val after = samePersonEntry(held, "a1")
        assertEquals("a1", after.createdId)
        assertTrue(after.attachedToExisting)
        assertNull(after.failure)
        assertTrue(after.duplicateCandidates.isEmpty())
        assertEquals(held.payloadJson, after.payloadJson)
    }

    @Test
    fun different_person_sends_again_with_the_candidates_acknowledged() {
        val held = entry(
            listOf(OutboxDuplicateCandidate("a1", "Giriraj Prasaad", "Bhuj"), OutboxDuplicateCandidate("a2", "G. Prasad")),
            payload = """{"name":"Giriraj Prasad","place":"Bhuj","duplicateAcknowledged":["a0"]}""",
        )
        val after = differentPersonEntry(held)
        val acked = Json.parseToJsonElement(after.payloadJson).jsonObject["duplicateAcknowledged"]!!.jsonArray
        assertEquals(listOf("a0", "a1", "a2"), acked.map { it.jsonPrimitive.content })
        assertNull(after.failure)
        assertNull(after.createdId)
        assertTrue(after.duplicateCandidates.isEmpty())
    }

    @Test
    fun a_merged_artisan_opens_its_survivor() {
        val merged = """{"detail":{"code":"artisan_merged","survivorId":"s1"}}"""
        assertEquals("s1", RecordOpen.mergedSurvivorId(404, merged))
        assertNull(RecordOpen.mergedSurvivorId(404, """{"detail":"Artisan not found"}"""))
        assertNull(RecordOpen.mergedSurvivorId(409, merged))
        assertNull(RecordOpen.mergedSurvivorId(404, null))
    }
}
