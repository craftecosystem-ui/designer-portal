package com.designprototype.workshop.data

import android.content.Context

internal suspend fun workshopPassFromScreen(context: Context, pass: suspend () -> SyncPassResult): SyncPassResult {
    val result = screenPass(context, pass) ?: return SyncPassResult(handedOff = true)
    if (result.stoppedOffline || result.skipped) BackgroundSync.requestSoon(context)
    return result
}
