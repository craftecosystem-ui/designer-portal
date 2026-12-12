package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class DwConditionalRequirementTest {

    private val designsOverride =
        FieldDto(key = "designsCountOverride", label = "Number of designs (override)", type = "INT")
    private val prototypesOverride =
        FieldDto(key = "prototypesCountOverride", label = "Number of prototypes (override)", type = "INT")
    private val reason =
        FieldDto(key = "countOverrideReason", label = "Reason for the override", type = "LONG_TEXT")

    private val outcomes = EntityDto(
        key = "outcomes",
        cardinality = "SINGLETON",
        title = "Outcomes",
        fields = listOf(designsOverride, prototypesOverride, reason),
    )

    private fun validate(vararg values: Pair<String, JsonPrimitive>) =
        DwValues.validate(outcomes, mapOf(*values), enforceRequired = false)

    @Test
    fun `an override count with no reason is refused, exactly as the server refuses it`() {
        val errors = validate("designsCountOverride" to JsonPrimitive(24))
        assertEquals(setOf("countOverrideReason"), errors.keys)
        assertEquals(
            "Reason for the override is required once Number of designs (override) or " +
                "Number of prototypes (override) is filled in.",
            errors.getValue("countOverrideReason"),
        )
    }

    @Test
    fun `an answered reason clears it`() {
        assertTrue(
            validate(
                "designsCountOverride" to JsonPrimitive(24),
                "countOverrideReason" to JsonPrimitive("The register counts a set as one design."),
            ).isEmpty()
        )
    }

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

    private fun asset(name: String): File = repoFile(
        "src/main/assets/$name",
        "app/src/main/assets/$name",
        "android/app/src/main/assets/$name",
    )

    @Test
    fun `the entity the APK ships fires the rule, with its own labels in the sentence`() {
        val schema: SchemaResponse = Json { ignoreUnknownKeys = true; isLenient = true }
            .decodeFromString(SchemaResponse.serializer(), asset("design-workshop-schema.json").readText())

        val shipped = schema.stages
            .flatMap { it.entities }
            .firstOrNull { it.key == "outcomes" }
        assertTrue(
            "the registry the APK ships no longer declares the `outcomes` entity the rule is keyed " +
                "by — CONDITIONALLY_REQUIRED is keyed by entity key and would now match nothing",
            shipped != null,
        )
        val entity = shipped!!

        val errors = DwValues.validate(
            entity,
            mapOf("designsCountOverride" to JsonPrimitive(24)),
            enforceRequired = false,
        )

        val labelOf = { key: String ->
            entity.field(key)?.label
                ?: throw AssertionError("the shipped `outcomes` entity no longer declares `$key`")
        }
        assertEquals(
            "${labelOf("countOverrideReason")} is required once ${labelOf("designsCountOverride")} " +
                "or ${labelOf("prototypesCountOverride")} is filled in.",
            errors["countOverrideReason"],
        )
    }
}
