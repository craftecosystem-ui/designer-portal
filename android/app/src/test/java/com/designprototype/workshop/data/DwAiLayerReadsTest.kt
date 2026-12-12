package com.designprototype.workshop.data

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class DwAiLayerReadsTest {

    @Test
    fun theServersMarketAnalysisReadsBackIntoTheSameFindings() {
        val stream = javaClass.getResourceAsStream("/dw-analysis-expected.json") ?: error("golden missing")
        val golden = Json.parseToJsonElement(stream.reader(Charsets.UTF_8).use { it.readText() }).jsonObject
        val market = golden.filterKeys { it.startsWith("market/") }
        assertTrue(market.isNotEmpty())
        for ((key, value) in market) {
            val served = value.jsonObject
            val findings = DwMarketAnalysis.fromPayload(served)
            assertEquals(key, served["bands"]?.jsonArray?.size ?: 0, findings.bands.size)
            assertEquals(key, served["swot"]?.jsonArray?.size ?: 0, findings.swot.size)
            assertEquals(key, served["cautions"]?.jsonArray?.size ?: 0, findings.cautions.size)
            assertEquals(key, findings, DwMarketAnalysis.fromPayload(DwMarketAnalysis.payload(findings)))
        }
    }

    @Test
    fun aMalformedMarketAnalysisIsEmptyRatherThanACrash() {
        val findings = DwMarketAnalysis.fromPayload(JsonObject(emptyMap()))
        assertTrue(findings.isEmpty)
    }
}
