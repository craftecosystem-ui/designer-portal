package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class DwWorkshopSearchRegistryTest {

    private val json = Json { ignoreUnknownKeys = true; isLenient = true; coerceInputValues = true }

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

    private val registry: SchemaResponse = json.decodeFromString(
        SchemaResponse.serializer(),
        repoFile(
            "src/main/assets/design-workshop-schema.json",
            "app/src/main/assets/design-workshop-schema.json",
            "android/app/src/main/assets/design-workshop-schema.json",
        ).readText()
    )

    @Test
    fun `every entity of the shipped registry can be searched`() {
        val unreachable = ArrayList<String>()
        var exercised = 0
        for (stage in registry.stages) {
            for (entity in stage.entities) {
                val probe = entity.liveFields.firstOrNull { DwFieldType.of(it.type).isFreeText }
                    ?: continue
                exercised += 1
                val values = mapOf<String, JsonElement>(probe.key to JsonPrimitive("koraput"))
                val singleton = entity.cardinality == "SINGLETON"
                val draft = WorkshopDraft(
                    workshopId = "dwlocal-registry",
                    stages = mapOf(
                        stage.key to StageDraft(
                            stageId = stage.key,
                            values = if (singleton) values else emptyMap(),
                            rows = if (singleton) {
                                emptyList()
                            } else {
                                listOf(DraftRow(id = dwRowId(entity.key, "row-1"), values = values))
                            },
                        )
                    ),
                )
                val hits = DwWorkshopSearch
                    .search(DwWorkshopSearch.buildIndex(registry, draft), "koraput").hits
                if (hits.none { it.entityKey == entity.key && it.fieldKey == probe.key }) {
                    unreachable.add("${stage.key}.${entity.key}.${probe.key}")
                }
            }
        }
        assertEquals(emptyList<String>(), unreachable)
        val unwritten = registry.stages.sumOf { stage ->
            stage.entities.count { entity ->
                entity.liveFields.all { it.reportRole == "HIDDEN" && !DwFieldType.of(it.type).isFreeText }
            }
        }
        assertEquals(1, unwritten)
        assertEquals(registry.stages.sumOf { it.entities.size } - unwritten, exercised)
    }
}
