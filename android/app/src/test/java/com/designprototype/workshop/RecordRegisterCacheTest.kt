package com.designprototype.workshop

import com.designprototype.workshop.data.ArtisanDto
import com.designprototype.workshop.data.DwReferenceOption
import org.junit.Assert.assertNull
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
}
