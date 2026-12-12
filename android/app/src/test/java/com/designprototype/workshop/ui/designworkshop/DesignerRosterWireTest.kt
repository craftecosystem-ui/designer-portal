package com.designprototype.workshop.ui.designworkshop

import com.designprototype.workshop.data.DesignerDirectoryEntryDto
import com.designprototype.workshop.data.DesignerRosterDto
import com.designprototype.workshop.data.PageResponse
import kotlinx.serialization.SerializationException
import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DesignerRosterWireTest {

    private val json = Json {
        ignoreUnknownKeys = true
        explicitNulls = false
        isLenient = true
        coerceInputValues = true
    }

    private val servedPage = """
        {
          "items": [
            {
              "id": "cmsroster0001",
              "email": "a.sharma@example.org",
              "fullName": "A. Sharma",
              "institution": "NID",
              "notes": null,
              "isActive": true,
              "revokedAt": null,
              "firstSeenAt": "2026-03-02T09:14:00+00:00",
              "createdAt": "2026-02-27T11:00:00+00:00",
              "updatedAt": "2026-03-02T09:14:00+00:00",
              "addedById": "cmsadmin0001"
            },
            {
              "id": "cmsroster0002",
              "email": "b.rao@example.org",
              "fullName": null,
              "institution": null,
              "notes": "Standing in for the Bagru cluster",
              "isActive": false,
              "revokedAt": "2026-07-19T05:00:00+00:00",
              "firstSeenAt": null,
              "createdAt": "2026-01-04T08:00:00+00:00",
              "updatedAt": "2026-07-19T05:00:00+00:00",
              "addedById": "cmsadmin0001"
            }
          ],
          "total": 2,
          "page": 1,
          "pageSize": 50,
          "pages": 1
        }
    """.trimIndent()

    @Test
    fun `the served roster decodes as a page`() {
        val page = json.decodeFromString<PageResponse<DesignerRosterDto>>(servedPage)

        assertEquals(2, page.items.size)
        assertEquals(2, page.total)
        assertEquals("a.sharma@example.org", page.items[0].email)
        assertFalse(page.items[1].isActive)
        assertNotNull(page.items[1].revokedAt)
        assertNull(page.items[1].firstSeenAt)
    }
}
