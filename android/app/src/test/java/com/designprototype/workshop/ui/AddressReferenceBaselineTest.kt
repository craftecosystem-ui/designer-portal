package com.designprototype.workshop.ui

import com.designprototype.workshop.data.AddressReferenceDto
import com.designprototype.workshop.data.LocationRequest
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class AddressReferenceBaselineTest {

    private fun asset(): File {
        val relative = listOf(
            "src/main/assets/$ADDRESS_REFERENCE_ASSET",
            "app/src/main/assets/$ADDRESS_REFERENCE_ASSET",
            "android/app/src/main/assets/$ADDRESS_REFERENCE_ASSET",
        )
        var dir: File? = File(".").absoluteFile
        while (dir != null) {
            for (path in relative) {
                val candidate = File(dir, path)
                if (candidate.isFile) return candidate
            }
            dir = dir.parentFile
        }
        throw AssertionError("$ADDRESS_REFERENCE_ASSET not found from ${File(".").absolutePath}")
    }

    private val shipped: AddressReferenceDto by lazy {
        val decoded = AddressReferenceBaseline.decode(asset().readText(Charsets.UTF_8))
        assertNotNull("the shipped baseline does not decode", decoded)
        decoded!!
    }

    @Test
    fun `the shipped baseline offers districts for every state it offers`() {
        val states = shipped.statesAndUnionTerritories
        assertEquals("every state and union territory ships", 36, states.size)
        assertEquals(BUNDLED_STATES, states)
        val byState = shipped.districts?.byState.orEmpty()
        for (state in states) {
            assertTrue("$state has no bundled districts", byState[state].orEmpty().isNotEmpty())
        }
        assertEquals(shipped.districts?.count, byState.values.sumOf { it.size })
    }

    @Test
    fun `a fresh install with no signal can answer both questions a new artisan needs`() {
        val chosen = chooseAddressReference(cached = null, bundled = shipped)!!
        assertTrue(chosen.bundled)
        val place = LocationRequest(
            latitude = 26.82,
            longitude = 75.54,
            state = "Rajasthan",
            district = chosen.reference.districts!!.byState.getValue("Rajasthan").first()
        )
        assertNull(artisanLocationRequirementError(place))
    }
}
