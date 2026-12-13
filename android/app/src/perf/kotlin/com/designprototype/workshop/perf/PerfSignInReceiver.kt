package com.designprototype.workshop.perf

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import com.designprototype.workshop.data.TokenStore
import com.designprototype.workshop.ui.markWalkthroughSeen

class PerfSignInReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val app = context.applicationContext
        val store = TokenStore(app)
        val token = intent.getStringExtra("token")
        if (token.isNullOrBlank()) {
            store.clear()
            resultCode = 2
            return
        }
        store.setToken(token)
        markWalkthroughSeen(app)
        resultCode = 1
    }
}
