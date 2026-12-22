package com.designprototype.workshop.analytics

internal object ScreenNames {
    const val DIALOG_TRANSCRIPT = "transcript.view"
    const val EXPLORER_MEDIA_PREVIEW = "data.media-preview"
    const val GATE_FORGOT_PASSWORD = "password.forgot"
    const val GATE_PASSWORD = "password.change-required"
    const val GATE_SET_PASSWORD_LINK = "password.set-link"
    const val GATE_SIGN_IN = "sign-in"
    const val GATE_TWO_STEP = "sign-in.two-step"
    const val GATE_USAGE_CONSENT = "sign-in.usage-consent"
    const val OVERLAY_TERMS = "terms"
    const val OVERLAY_WALKTHROUGH = "walkthrough"
    const val QUESTIONNAIRE_COVERAGE = "questionnaire.coverage"
    const val QUESTIONNAIRE_FORMS = "questionnaire.forms"
    const val QUESTIONNAIRE_INBOX = "questionnaire.inbox"
    const val QUESTIONNAIRE_JOIN = "questionnaire.join"
    const val QUESTIONNAIRE_READ_VIEW = "questionnaire.session-view"
    const val QUESTIONNAIRE_RECORDINGS = "questionnaire.recordings"
    const val QUESTIONNAIRE_SESSIONS = "questionnaire.sessions"
    const val QUESTIONNAIRE_START_SESSION = "questionnaire.session-new"
    const val QUESTIONNAIRE_WORKSPACE = "questionnaire.session"

    fun entry(place: String, key: String): String = ENTRY.getValue("$place:$key")

    fun adminHub(key: String): String = ADMIN_HUB.getValue(key)

    private val ENTRY: Map<String, String> = mapOf(
        "Browse:ARTISAN" to "artisan.list",
        "Browse:CONSOLIDATED_QUESTIONNAIRE" to "questionnaire.consolidated",
        "Browse:CRAFT" to "craft.list",
        "Browse:DATA_BROWSER" to "data.entry",
        "Browse:MAP" to "map",
        "Browse:MEDIA" to "media.list",
        "Browse:PROCESS" to "process.list",
        "Browse:PRODUCT" to "product.list",
        "Browse:QUESTIONNAIRE" to "questionnaire.interviews",
        "Browse:SEARCH" to "search",
        "Browse:SHARING" to "sharing",
        "Browse:TASKS" to "tasks",
        "Browse:TOOL" to "tool.list",
        "Browse:USERS" to "users",
        "Browse:VIEW_DATA" to "records.browse",
        "Browse:WORKSHOP" to "workshop.list",
        "Browse:WORKSHOP_ACCESS" to "workshop-access",
        "Create:ARTISAN" to "artisan.new",
        "Create:CONSOLIDATED_QUESTIONNAIRE" to "questionnaire.consolidated",
        "Create:CRAFT" to "craft.new",
        "Create:DATA_BROWSER" to "data.entry",
        "Create:MAP" to "map",
        "Create:MEDIA" to "media.upload",
        "Create:PROCESS" to "process.new",
        "Create:PRODUCT" to "product.new",
        "Create:QUESTIONNAIRE" to "questionnaire.sessions",
        "Create:SEARCH" to "search",
        "Create:SHARING" to "sharing",
        "Create:TASKS" to "tasks",
        "Create:TOOL" to "tool.new",
        "Create:USERS" to "users",
        "Create:VIEW_DATA" to "records.browse",
        "Create:WORKSHOP" to "workshop.new",
        "Create:WORKSHOP_ACCESS" to "workshop-access",
        "Edit:ARTISAN" to "artisan.edit",
        "Edit:CONSOLIDATED_QUESTIONNAIRE" to "questionnaire.consolidated",
        "Edit:CRAFT" to "craft.edit",
        "Edit:DATA_BROWSER" to "data.entry",
        "Edit:MAP" to "map",
        "Edit:MEDIA" to "media.edit",
        "Edit:PROCESS" to "process.edit",
        "Edit:PRODUCT" to "product.edit",
        "Edit:QUESTIONNAIRE" to "questionnaire.session",
        "Edit:SEARCH" to "search",
        "Edit:SHARING" to "sharing",
        "Edit:TASKS" to "tasks",
        "Edit:TOOL" to "tool.edit",
        "Edit:USERS" to "users",
        "Edit:VIEW_DATA" to "records.browse",
        "Edit:WORKSHOP" to "workshop.edit",
        "Edit:WORKSHOP_ACCESS" to "workshop-access",
        "View:ARTISAN" to "artisan.view",
        "View:CONSOLIDATED_QUESTIONNAIRE" to "questionnaire.consolidated",
        "View:CRAFT" to "craft.view",
        "View:DATA_BROWSER" to "data.entry",
        "View:MAP" to "map",
        "View:MEDIA" to "media.view",
        "View:PROCESS" to "process.view",
        "View:PRODUCT" to "product.view",
        "View:QUESTIONNAIRE" to "questionnaire.interview",
        "View:SEARCH" to "search",
        "View:SHARING" to "sharing",
        "View:TASKS" to "tasks",
        "View:TOOL" to "tool.view",
        "View:USERS" to "users",
        "View:VIEW_DATA" to "records.browse",
        "View:WORKSHOP" to "workshop.view",
        "View:WORKSHOP_ACCESS" to "workshop-access"
    )

    private val ADMIN_HUB: Map<String, String> = mapOf(
        "ACCESS_REQUESTS" to "workshop-access.manage",
        "API_KEYS" to "admin.api-keys",
        "FEEDBACK" to "admin.feedback",
        "RECOVERED" to "admin.recovered-recordings",
        "REVIEWS" to "review.queue",
        "SETTINGS" to "admin.transcription",
        "TASKS" to "admin.tasks",
        "TOOLS" to "tool.assign",
        "USAGE" to "admin.usage",
        "WORKSHOPS" to "admin.workshop-assignments"
    )
}
