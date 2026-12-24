package com.designprototype.workshop.data

import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonArray
import kotlinx.serialization.json.add
import org.junit.Assert.assertFalse
import org.junit.Test

class DwGalleryFloorTest {

    private val registry = SchemaResponse(
        version = "floor-spec",
        stages = listOf(
            StageDto(
                number = 4, key = "CLUSTER_CRAFT_BACKGROUND", title = "Cluster, Area & Craft Background",
                entities = listOf(
                    EntityDto(
                        key = "clusterBackground", name = "DwClusterBackground", cardinality = "SINGLETON",
                        title = "Cluster & craft background",
                        fields = listOf(
                            FieldDto(
                                key = "clusterName", label = "Cluster name", type = "TEXT",
                                tier = "BASIC", required = true,
                            ),
                            FieldDto(
                                key = "motifPhotos", label = "Traditional motif photographs",
                                type = "IMAGE_LIST", tier = "STANDARD", required = false,
                                maxItems = 25, minItems = 25,
                            ),
                            FieldDto(
                                key = "contemporaryMotifPhotos", label = "Contemporary motif photographs",
                                type = "IMAGE_LIST", tier = "STANDARD", required = false,
                                maxItems = 25, minItems = 25,
                            ),
                            FieldDto(
                                key = "clusterPhotos", label = "Cluster photographs",
                                type = "IMAGE_LIST", tier = "STANDARD", required = false,
                            ),
                        ),
                    )
                ),
            ),
        ),
    )

    private val stage = registry.stages.single()

    private fun gallery(count: Int): JsonElement =
        buildJsonArray { repeat(count) { index -> add(JsonPrimitive("media-$index")) } }

    @Test
    fun `a short gallery raises no validation error, even under enforceRequired`() {
        val entity = stage.singleton!!
        val errors = DwValues.validate(
            entity = entity,
            data = mapOf(
                "clusterName" to JsonPrimitive("Bagru"),
                "motifPhotos" to gallery(20),
            ),
            enforceRequired = true,
        )
        assertFalse("the floor must never reach the validator", errors.containsKey("motifPhotos"))
        assertFalse(errors.containsKey("contemporaryMotifPhotos"))
    }
}
