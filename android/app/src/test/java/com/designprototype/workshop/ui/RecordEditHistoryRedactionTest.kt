package com.designprototype.workshop.ui

import com.designprototype.workshop.data.RevisionChange
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class RecordEditHistoryRedactionTest {

    private fun str(value: String?) = value?.let { JsonPrimitive(it) } ?: JsonNull

    private fun row(field: String, old: String?, new: String?) =
        recordRevisionChangeRow(field, RevisionChange(old = str(old), new = str(new)))

    @Test
    fun anUnmaskedAadhaarNeverReachesTheScreen() {
        val aadhaar = "123456789012"
        val cleared = row("aadhaarNumber", aadhaar, null)
        assertTrue(cleared.redacted)
        assertEquals(RecordRevisionRedaction.HAD_VALUE, cleared.old)
        assertEquals(RecordRevisionRedaction.CLEARED, cleared.new)
        assertNoDigitOf(aadhaar, cleared)

        val replaced = row("aadhaarNumber", aadhaar, "999988887777")
        assertTrue(replaced.redacted)
        assertEquals(RecordRevisionRedaction.HAD_VALUE, replaced.old)
        assertEquals(RecordRevisionRedaction.REPLACED, replaced.new)
        assertNoDigitOf(aadhaar, replaced)
        assertNoDigitOf("999988887777", replaced)
    }

    @Test
    fun aContainerUnderAnIdentityColumnIsNotPrintedEither() {
        val blob: JsonObject = buildJsonObject {
            put("note", JsonPrimitive("123456789012"))
        }
        val r = recordRevisionChangeRow("aadhaarNumber", RevisionChange(old = blob, new = JsonNull))
        assertTrue(r.redacted)
        assertEquals(RecordRevisionRedaction.HAD_VALUE, r.old)
        assertEquals(RecordRevisionRedaction.CLEARED, r.new)
        assertNoDigitOf("123456789012", r)
        assertFalse("the container's keys crossed too", r.text().contains("note"))
    }

    private fun RecordRevisionChangeRow.text() = "$field: $old → $new"

    private fun assertNoDigitOf(secret: String, r: RecordRevisionChangeRow) {
        assertFalse("the row still carries \"$secret\": ${r.text()}", r.text().contains(secret))
        for (start in 0..(secret.length - 4)) {
            val chunk = secret.substring(start, start + 4)
            assertFalse("the row leaks \"$chunk\" of \"$secret\": ${r.text()}", r.text().contains(chunk))
        }
    }

    @Test
    fun theKeyMaskedColumnsStillMatchTheBackendReadPath() {
        val source = backendFile("app/services/records.py")
        val m = Regex("""_IDENTITY_KEYS\s*=\s*\(([^)]*)\)""").find(source)
        assertTrue("records._IDENTITY_KEYS is no longer a literal tuple", m != null)
        val keys = Regex("\"([A-Za-z][A-Za-z0-9_]*)\"").findAll(m!!.groupValues[1])
            .map { it.groupValues[1] }
            .toSet()
        assertEquals(
            "RecordRevisionRedaction.SERVER_MASKED_FIELDS is the set the read path masks by key name; " +
                "it has drifted from records._IDENTITY_KEYS",
            keys,
            RecordRevisionRedaction.SERVER_MASKED_FIELDS
        )
        assertTrue(
            "every key-masked column must also be a redacted column",
            RecordRevisionRedaction.FIELDS.containsAll(RecordRevisionRedaction.SERVER_MASKED_FIELDS)
        )
    }

    private fun repoFile(path: String): String {
        val file = File("../../$path")
        assertTrue(
            "expected $path at ${file.absolutePath}. This test pins the handset's copy of a " +
                "redaction decision against the original; if the tree moved, fix the path — do not " +
                "delete the assertion, because a silent copy is exactly how this leaks.",
            file.exists()
        )
        return file.readText(Charsets.UTF_8)
    }

    private fun backendFile(path: String): String = repoFile("backend/$path")
}
