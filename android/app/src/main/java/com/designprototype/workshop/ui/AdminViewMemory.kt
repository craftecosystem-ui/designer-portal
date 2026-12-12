package com.designprototype.workshop.ui

import android.content.Context
import com.designprototype.workshop.data.attempt

private const val ADMIN_VIEW_PREFS = "design_workshop_admin_view"

fun adminViewKey(userId: String): String = "admin_view:$userId"

fun restoredAdminView(stored: Boolean?, isMasterAdmin: Boolean): Boolean = stored ?: isMasterAdmin

fun readAdminView(context: Context, userId: String): Boolean? = attempt {
    val prefs = context.getSharedPreferences(ADMIN_VIEW_PREFS, Context.MODE_PRIVATE)
    val key = adminViewKey(userId)
    if (prefs.contains(key)) prefs.getBoolean(key, false) else null
}.getOrNull()

fun writeAdminView(context: Context, userId: String, on: Boolean) {
    val _ = attempt {
        context.getSharedPreferences(ADMIN_VIEW_PREFS, Context.MODE_PRIVATE)
            .edit()
            .putBoolean(adminViewKey(userId), on)
            .apply()
    }
}
