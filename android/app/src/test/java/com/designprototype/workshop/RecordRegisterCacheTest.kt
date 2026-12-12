package com.designprototype.workshop

import com.designprototype.workshop.data.ArtisanDto
import com.designprototype.workshop.data.DwReferenceOption
import com.designprototype.workshop.data.DwReferenceStore
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class RecordRegisterCacheTest {

    @Test
    fun `an artisan linked to no craft round-trips to a null craftId, not an empty string`() {
        val artisan = ArtisanDto(id = "artisan-2", name = "Unlinked", place = "Somewhere", status = "", craftId = null)
        val restored = optionToArtisan(artisanToOption(artisan))
        assertNull(restored?.craftId)
    }

    @Test
    fun `every decode refuses a blank id rather than manufacturing a record with none`() {
        val blank = DwReferenceOption(id = "", label = "Ghost")
        assertNull(optionToCraft(blank))
        assertNull(optionToArtisan(blank))
        assertNull(optionToProduct(blank))
        assertNull(optionToTool(blank))
    }

    @Test
    fun `the four register keys are pairwise distinct and none collides with a stage REF model name`() {
        val registers = listOf(REGISTER_CRAFT, REGISTER_ARTISAN, REGISTER_PRODUCT, REGISTER_TOOL)
        assertEquals(
            "the four record-form register keys must be pairwise distinct",
            registers.size,
            registers.toSet().size
        )
        val stageModelNames = setOf("Craft", "Artisan", "Product", "Tool")
        for (register in registers) {
            assertTrue(
                "\"$register\" collides with a design-workshop stage's own REF model name",
                register !in stageModelNames
            )
        }
        for (register in registers) {
            val key = DwReferenceStore.cacheKey(register, "ALL", "some-workshop-id", "")
            assertTrue(
                "\"$register\"'s cache key must resolve to the ALL owner regardless of any workshop id",
                key.startsWith("${register}__ALL__")
            )
        }
    }
}
