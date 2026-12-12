package com.designprototype.workshop.data

import com.designprototype.workshop.BuildConfig
import kotlinx.coroutines.runBlocking
import okhttp3.HttpUrl
import okhttp3.HttpUrl.Companion.toHttpUrl
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Protocol
import okhttp3.Request
import okhttp3.Response
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import retrofit2.HttpException

class SessionEndedSignalTest {

    @get:Rule
    val folder = TemporaryFolder()

    private val held = "session-this-handset-holds"

    private val api: HttpUrl = BuildConfig.DEFAULT_API_BASE_URL.toHttpUrl()

    private class Answer(val code: Int, val body: String = "{}", val headers: Map<String, String> = emptyMap())

    private val ended = Answer(401, """{"detail":"This session is no longer valid. Sign in again."}""")

    private val gated = Answer(
        401,
        """{"detail":"Choose a new password to continue."}""",
        headers = mapOf(PASSWORD_CHANGE_REQUIRED_HEADER to "1"),
    )

    private val sent = mutableListOf<Request>()

    private fun stack(store: TokenStore, answer: (Request) -> Answer): OkHttpClient =
        ApiClient.httpClient(store).newBuilder()
            .addInterceptor { chain ->
                val request = chain.request()
                sent += request
                val canned = answer(request)
                Response.Builder()
                    .request(request)
                    .protocol(Protocol.HTTP_1_1)
                    .code(canned.code)
                    .message("Canned")
                    .apply { canned.headers.forEach { (name, value) -> header(name, value) } }
                    .body(canned.body.toResponseBody("application/json".toMediaType()))
                    .build()
            }
            .build()

    private fun repository(store: TokenStore, answer: (Request) -> Answer): WorkshopRepository {
        val service = ApiClient.retrofit(store).newBuilder()
            .client(stack(store, answer))
            .build()
            .create(WorkshopRepositoryApi::class.java)
        return WorkshopRepository(service, store)
    }

    private fun signedIn(): TokenStore = TokenStore(InMemoryContext(folder.root)).apply { setToken(held) }

    private fun raisedBy(block: () -> Unit): Pair<Long, Long> {
        val endedBefore = SessionEndedSignal.raises.value
        val gatedBefore = PasswordChangeSignal.raises.value
        block()
        return (SessionEndedSignal.raises.value - endedBefore) to (PasswordChangeSignal.raises.value - gatedBefore)
    }

    @Test
    fun `a tokened request answered by a plain 401 raises SessionEndedSignal and not PasswordChangeSignal`() {
        val store = signedIn()
        val repository = repository(store) { ended }
        var failure: Throwable? = null

        val (endedRaises, gatedRaises) = raisedBy {
            failure = runCatching { runBlocking { repository.refreshUser() } }.exceptionOrNull()
        }

        assertEquals("the session root was told", 1L, endedRaises)
        assertEquals("the gate was not", 0L, gatedRaises)
        assertEquals("Bearer $held", sent.single().header("Authorization"))

        val refused = failure as HttpException
        assertEquals(401, refused.code())
        assertTrue("the record outbox keeps the entry", repository.isTransient(refused))
        assertTrue("the design-workshop pass stops without parking anything", repository.isConnectionFailure(refused))
        assertEquals("This session is no longer valid. Sign in again.", refused.apiErrorMessage("no sentence"))
        assertEquals(held, store.getToken())
    }

    @Test
    fun `a gated 401 raises only PasswordChangeSignal`() {
        val store = signedIn()
        val repository = repository(store) { gated }

        val raised = raisedBy { val _ = runCatching { runBlocking { repository.refreshUser() } } }

        assertEquals("a live session owing a password is not an ended one", 0L to 1L, raised)
    }

    @Test
    fun `a 401 from anywhere but the API raises nothing`() {
        val store = signedIn()
        val client = stack(store) { ended }

        val elsewhere = raisedBy {
            client.newCall(Request.Builder().url("https://elsewhere.example.org/api/me").build()).execute().close()
        }
        val fromTheApi = raisedBy {
            client.newCall(Request.Builder().url(api.resolve("me")!!).build()).execute().close()
        }

        assertEquals(0L to 0L, elsewhere)
        assertEquals(1L to 0L, fromTheApi)
    }

    @Test
    fun `the credential writes reach the wire one-shot, and nothing else does`() {
        val store = signedIn()
        val service = ApiClient.retrofit(store).newBuilder()
            .client(stack(store) { Answer(200, """{"ok":true}""") })
            .build()
            .create(WorkshopRepositoryApi::class.java)

        runBlocking {
            val _ = runCatching { service.changeOwnPassword(ChangePasswordRequest(currentPassword = "a", newPassword = "b")) }
            val _ = runCatching { service.setPasswordWithLink(SetPasswordRequest(token = "a-link", password = "chosen-by-meera")) }
            val _ = runCatching { service.issuePasswordLink(IssuePasswordLinkRequest(userId = "u-2")) }
            val _ = runCatching { service.revokePasswordLink("link-1") }
            val _ = runCatching { service.checkPasswordLinkInBody(PasswordLinkCheckRequest(token = "a-link")) }
            runCatching { service.login(LoginRequest(email = "meera@example.org", password = "chosen-by-meera")) }
        }

        val oneShot = sent.associate { it.url.encodedPath.removePrefix(api.encodedPath) to it.body?.isOneShot() }
        assertEquals(
            mapOf(
                "auth/change-password" to true,
                "auth/set-password" to true,
                "auth/password-links" to true,
                "auth/password-links/link-1/revoke" to false,
                "auth/set-password/check" to false,
                "auth/login" to false,
            ),
            oneShot,
        )
    }
}
