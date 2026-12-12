package com.designprototype.workshop.data

import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Test
import retrofit2.HttpException
import retrofit2.Response

class RefusalSentenceTest {

    private fun http(code: Int, body: String, type: String = "application/json"): HttpException = HttpException(
        Response.error<Any>(code, body.toResponseBody(type.toMediaTypeOrNull()))
    )

    private val oldPydanticCraftName =
        """{"detail":[{"type":"string_too_short","loc":["body","craftName"],"msg":"String should have at least 1 character","input":"","ctx":{"min_length":1}}]}"""

    private val newValidationShape =
        """{"detail":[{"type":"string_too_short","loc":["body","craftName"],"field":"craftName","label":"Craft name","msg":"Craft name can't be empty."}],""" +
            """"message":"Craft name can't be empty.","code":"validation_failed"}"""

    @Test
    fun `an old server's pydantic list names the field it refused`() {
        val refusal = http(422, oldPydanticCraftName).apiRefusal("Unable to save tool")
        assertEquals("Craft name: String should have at least 1 character.", refusal.message)
        assertEquals(listOf("craftName"), refusal.namedFields)
        assertFalse(refusal.schemaSkew)
    }

    @Test
    fun `a new server's validation sentence is shown as written`() {
        val refusal = http(422, newValidationShape).apiRefusal("Unable to save tool")
        assertEquals("Craft name can't be empty.", refusal.message)
        assertEquals(listOf("craftName"), refusal.namedFields)
        assertEquals("Craft name can't be empty.", http(422, newValidationShape).userMessage("Unable to save tool"))
        assertEquals("Craft name can't be empty.", http(422, newValidationShape).apiErrorMessage("Unable to save tool"))
    }
}
