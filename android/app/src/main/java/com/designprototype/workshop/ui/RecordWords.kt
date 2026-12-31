package com.designprototype.workshop.ui

import java.util.Locale

private val STORED_CODE = Regex("[A-Z0-9_]+")

fun recordWords(value: String?): String? {
    val stored = value?.trim()?.takeIf { it.isNotEmpty() } ?: return null
    if (!STORED_CODE.matches(stored)) return stored
    return stored.replace('_', ' ').lowercase(Locale.ROOT).replaceFirstChar { it.uppercaseChar() }
}

fun recordFieldName(name: String): String =
    name.replace(Regex("([a-z0-9])([A-Z])"), "$1 $2")
        .replace(Regex(" Id$"), "")
        .replace(Regex(" Ids$"), "s")
        .replaceFirstChar { it.uppercase() }

fun allRecordsLine(recordType: String): String {
    val kind = when (recordType) {
        SearchRecordTypes.ARTISAN,
        SearchRecordTypes.WORKSHOP,
        SearchRecordTypes.PRODUCT,
        SearchRecordTypes.TOOL,
        SearchRecordTypes.MEDIA -> "$recordType "
        else -> ""
    }
    return "All ${kind}records, newest first."
}
