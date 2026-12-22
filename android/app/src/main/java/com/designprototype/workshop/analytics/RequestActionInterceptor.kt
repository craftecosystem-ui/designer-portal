package com.designprototype.workshop.analytics

import com.designprototype.workshop.BuildConfig
import okhttp3.HttpUrl
import okhttp3.HttpUrl.Companion.toHttpUrlOrNull
import okhttp3.Interceptor

internal object RequestActionMatcher {
    private class Rule(val method: String, val parts: List<Regex>, val action: String)

    private val ignored: List<Rule> by lazy {
        RequestActions.IGNORED.map { (method, route) -> Rule(method, compile(route), "") }
    }

    private val rules: List<Rule> by lazy {
        RequestActions.RULES.map { (method, route, action) -> Rule(method, compile(route), action) }
    }

    fun actionFor(method: String, path: String): String? {
        val upper = method.uppercase()
        val parts = segments(path)
        if (ignored.any { it.matches(upper, parts) }) return null
        return rules.firstOrNull { it.matches(upper, parts) }?.action
    }

    private fun Rule.matches(upper: String, path: List<String>): Boolean =
        method == upper && parts.size == path.size && parts.indices.all { parts[it].matches(path[it]) }

    private fun segments(path: String): List<String> =
        path.substringBefore('?').split('/').filter { it.isNotEmpty() }

    private fun compile(route: String): List<Regex> = segments(route).map { segment ->
        Regex(segment.split("{id}").joinToString("[^/]+") { Regex.escape(it) })
    }
}

fun screenActionInterceptor(
    apiBase: HttpUrl? = BuildConfig.DEFAULT_API_BASE_URL.toHttpUrlOrNull()
): Interceptor = Interceptor { chain ->
    val request = chain.request()
    val screen = ScreenTracker.currentScreen()
    val response = chain.proceed(request)
    val url = request.url
    if (screen != null && response.isSuccessful && apiBase != null && url.scheme == apiBase.scheme &&
        url.host == apiBase.host && url.port == apiBase.port && url.encodedPath.startsWith(apiBase.encodedPath)
    ) {
        val path = "/" + url.encodedPath.removePrefix(apiBase.encodedPath).trimStart('/')
        RequestActionMatcher.actionFor(request.method, path)?.let { ScreenTracker.actionOn(screen, it) }
    }
    response
}
