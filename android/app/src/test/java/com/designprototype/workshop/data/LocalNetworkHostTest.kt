package com.designprototype.workshop.data

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class LocalNetworkHostTest {

    @Test
    fun `production and every public host answer no`() {
        assertFalse(apiHostNeedsLocalNetwork("https://d3ekigkotd1xa2.cloudfront.net/api/"))
        assertFalse(apiHostNeedsLocalNetwork("https://example.org/api/"))
        assertFalse(apiHostNeedsLocalNetwork("http://8.8.8.8:8000/api/"))
        assertFalse(apiHostNeedsLocalNetwork("http://[2001:db8::1]:8000/api/"))
    }
}
