package com.designprototype.workshop.data

import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

class MediaUrlRefreshTest {

    private val mediaId = "cm-pit-loom-photo"

    private fun signed(stamp: String, expiresIn: Long): String =
        "https://bucket.s3.dualstack.ap-south-1.amazonaws.com/media/u1/pit-loom.jpg" +
            "?X-Amz-Algorithm=AWS4-HMAC-SHA256" +
            "&X-Amz-Date=$stamp" +
            "&X-Amz-Expires=$expiresIn" +
            "&X-Amz-SignedHeaders=host" +
            "&X-Amz-Signature=8f2c0b2ab1de"

    private val noon = 1_788_429_600_000L

    @Before
    fun clearLedger() {
        MediaUrlRefresh.resetLedger()
    }

    @Test
    fun `a signature minted a minute ago is alive, one minted an hour ago is not`() {
        assertFalse(MediaUrlRefresh.isExpired(signed("20260903T095900Z", 900L), noon))
        assertTrue(MediaUrlRefresh.isExpired(signed("20260903T090000Z", 900L), noon))
    }

    @Test
    fun `offline is decided BEFORE the ledger, so a failed offline read costs no attempt`() {
        val url = signed("20260903T090000Z", 900L)
        var reloads = 0

        runBlocking {
            repeat(4) { MediaUrlRefresh.refreshOnce(mediaId, url, null, online = false) { reloads++; null } }
        }

        assertEquals(0, reloads)
        assertFalse(MediaUrlRefresh.hasAttempted(mediaId, url))
        assertEquals(
            MediaUrlRefresh.Verdict.REFRESH,
            MediaUrlRefresh.verdictFor(mediaId, url, null, online = true)
        )
    }

    @Test
    fun `one failure is one reload, and the fresh url comes back`() = runBlocking {
        val stale = signed("20260903T090000Z", 900L)
        val fresh = signed("20260903T100000Z", 900L)
        var reloads = 0

        val answer = MediaUrlRefresh.refreshOnce(mediaId, stale, null, online = true) {
            reloads++
            fresh
        }

        assertEquals(fresh, answer)
        assertEquals(1, reloads)
    }

    @Test
    fun `THE SECOND FAILURE OF THE SAME URL COSTS NOTHING`() = runBlocking {
        val stale = signed("20260903T090000Z", 900L)
        var reloads = 0
        val reload: suspend (String) -> String? = { reloads++; signed("20260903T100000Z", 900L) }

        MediaUrlRefresh.refreshOnce(mediaId, stale, null, online = true, reload = reload)
        val second = MediaUrlRefresh.refreshOnce(mediaId, stale, null, online = true, reload = reload)

        assertNull(second)
        assertEquals(1, reloads)
    }

    private fun cdnSigned(expiresAtSeconds: Long): String =
        "https://d111111abcdef8.cloudfront.net/media/u1/pit-loom.jpg" +
            "?response-content-disposition=inline%3B%20filename%3D%22pit-loom.jpg%22" +
            "&response-content-type=image%2Fjpeg" +
            "&Expires=$expiresAtSeconds" +
            "&Signature=Q2xvdWRGcm9udA__~abc-def" +
            "&Key-Pair-Id=K2JCJMDEHXQW5F"

    @Test
    fun `a CloudFront signed url reads as signed and dies at its Expires`() {
        val url = cdnSigned(noon / 1000L)
        assertTrue(MediaUrlRefresh.isPresigned(url))
        assertEquals(noon, MediaUrlRefresh.expiresAtMillis(url))
        assertFalse(MediaUrlRefresh.isExpired(url, noon - 11_000L))
        assertTrue(MediaUrlRefresh.isExpired(url, noon - 10_000L))
    }
}
