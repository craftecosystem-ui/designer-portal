package com.designprototype.workshop.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DwDictationLadderTest {

    private val galaxyM32 = DwRecognitionSupport(
        installedOnDevice = listOf("en-GB"),
        supportedOnDevice = listOf("en-US", "en-IN", "hi-IN", "de-DE", "ja-JP"),
        pendingOnDevice = emptyList(),
        online = emptyList(),
    )

    private val odiaOnM32 = dwPackState("or-IN", galaxyM32)

    private fun conditions(
        packState: DwPackState,
        onDeviceEngine: Boolean = true,
        networkRecogniser: Boolean = true,
        online: Boolean = true,
        serverRouteUnavailable: Boolean = false,
        deviceRefusedLanguage: Boolean = false,
        tier3Consent: DwTier3Consent = DwTier3Consent.GRANTED,
        dailyCapSpent: Boolean = false,
        dailyCapLimit: Int? = null,
        workshopOnServer: Boolean = true,
        appModelServesLanguage: Boolean = false,
        appModelRefusedLanguage: Boolean = false,
    ) = DwDictationConditions(
        languageLabel = "Odia",
        packState = packState,
        onDeviceEngine = onDeviceEngine,
        networkRecogniser = networkRecogniser,
        online = online,
        serverRouteUnavailable = serverRouteUnavailable,
        deviceRefusedLanguage = deviceRefusedLanguage,
        appModelServesLanguage = appModelServesLanguage,
        appModelRefusedLanguage = appModelRefusedLanguage,
        tier3Consent = tier3Consent,
        dailyCapSpent = dailyCapSpent,
        dailyCapLimit = dailyCapLimit,
        workshopOnServer = workshopOnServer,
    )

    @Test
    fun `the seventeen reach the server before Google's network engine`() {
        assertEquals(DwPackState.NO_OFFLINE_PACK, odiaOnM32)
        val plan = dwDictationLadder(conditions(odiaOnM32))
        assertEquals(
            listOf(DwDictationRung.SERVER_DICTATE, DwDictationRung.NETWORK_RECOGNISER),
            plan.rungs
        )
        assertNull("A ladder with rungs left must not also carry a giving-up sentence", plan.exhausted)
    }

    @Test
    fun `an installed pack is still asked first`() {
        val plan = dwDictationLadder(conditions(DwPackState.INSTALLED))
        assertEquals(DwDictationRung.ON_DEVICE_PACK, plan.first)
        assertEquals(
            listOf(
                DwDictationRung.ON_DEVICE_PACK,
                DwDictationRung.SERVER_DICTATE,
                DwDictationRung.NETWORK_RECOGNISER,
            ),
            plan.rungs
        )
    }

    @Test
    fun `no connection still dictates in a language whose pack is on the phone`() {
        val plan = dwDictationLadder(conditions(DwPackState.INSTALLED, online = false))
        assertEquals(listOf(DwDictationRung.ON_DEVICE_PACK), plan.rungs)
        assertNull(plan.exhausted)
    }

    @Test
    fun `every combination obeys the rules each rung is allowed to exist under`() {
        var checked = 0
        DwPackState.values().forEach { packState ->
            listOf(false, true).forEach { onDeviceEngine ->
                listOf(false, true).forEach { networkRecogniser ->
                    listOf(false, true).forEach { online ->
                        listOf(false, true).forEach { serverUnavailable ->
                            listOf(false, true).forEach { refused ->
                                DwTier3Consent.values().forEach { consent ->
                                    listOf(false, true).forEach { capSpent ->
                                        listOf(null, 0, 40)
                                            .flatMap { limit -> listOf(false, true).map { limit to it } }
                                            .forEach { (capLimit, onServer) ->
                                            checked++
                                            val conditions = conditions(
                                                packState = packState,
                                                onDeviceEngine = onDeviceEngine,
                                                networkRecogniser = networkRecogniser,
                                                online = online,
                                                serverRouteUnavailable = serverUnavailable,
                                                deviceRefusedLanguage = refused,
                                                tier3Consent = consent,
                                                dailyCapSpent = capSpent,
                                                dailyCapLimit = capLimit,
                                                workshopOnServer = onServer,
                                            )
                                            val plan = dwDictationLadder(conditions)

                                            assertEquals(
                                                "A rung must never be offered twice — that is the bounce the " +
                                                    "one-shot `retried` flag used to prevent: $conditions",
                                                plan.rungs.distinct(),
                                                plan.rungs
                                            )
                                            assertEquals(
                                                "A ladder is exhausted exactly when it has no rungs: $conditions",
                                                plan.rungs.isEmpty(),
                                                plan.exhausted != null
                                            )
                                            if (plan.rungs.contains(DwDictationRung.ON_DEVICE_PACK)) {
                                                assertTrue("No engine, no rung 1: $conditions", onDeviceEngine)
                                                assertFalse("A refused engine gets no turn: $conditions", refused)
                                            }
                                            if (plan.rungs.contains(DwDictationRung.SERVER_DICTATE)) {
                                                assertTrue("An upload needs a connection: $conditions", online)
                                                assertFalse(
                                                    "A server that said it is not configured is not asked again: $conditions",
                                                    serverUnavailable
                                                )
                                                assertNotEquals(
                                                    "Nothing may be sent from a workshop whose artisan refused: $conditions",
                                                    DwTier3Consent.REFUSED,
                                                    consent
                                                )
                                                assertFalse(
                                                    "A spent allowance may not be spent again: $conditions",
                                                    capSpent
                                                )
                                                assertTrue(
                                                    "There is no gated route to post to without a workshop: $conditions",
                                                    onServer
                                                )
                                            }
                                            if (plan.rungs.contains(DwDictationRung.NETWORK_RECOGNISER)) {
                                                assertTrue("Google's network engine needs a connection: $conditions", online)
                                                assertTrue("No speech service, no rung 3: $conditions", networkRecogniser)
                                            }
                                            plan.exhausted?.let { assertSentence(it) }
                                            plan.suppressed?.let {
                                                assertSentence(it)
                                                assertTrue(
                                                    "A suppression note needs a rung left to be about: $conditions",
                                                    plan.rungs.isNotEmpty()
                                                )
                                                assertNull(
                                                    "One withheld rung, one sentence: $conditions",
                                                    plan.exhausted
                                                )
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        assertEquals(
            "Every combination must actually have been visited",
            7 * 2 * 2 * 2 * 2 * 2 * 3 * 2 * 3 * 2,
            checked
        )
    }

    @Test
    fun `our model sits below Android's own pack and above everything that costs money`() {
        val plan = dwDictationLadder(
            conditions(DwPackState.INSTALLED, appModelServesLanguage = true)
        )
        assertEquals(
            listOf(
                DwDictationRung.ON_DEVICE_PACK,
                DwDictationRung.APP_SPEECH_MODEL,
                DwDictationRung.SERVER_DICTATE,
                DwDictationRung.NETWORK_RECOGNISER,
            ),
            plan.rungs
        )
    }

    private fun assertSentence(text: String?): String {
        assertNotNull("A sentence was expected and there was none", text)
        val sentence = text!!
        assertTrue("Blank is not an answer", sentence.isNotBlank())
        assertTrue("An error must be a sentence, not a fragment: $sentence", sentence.length > 30)
        assertTrue("A sentence ends in a full stop: $sentence", sentence.trim().endsWith("."))
        return sentence
    }
}
