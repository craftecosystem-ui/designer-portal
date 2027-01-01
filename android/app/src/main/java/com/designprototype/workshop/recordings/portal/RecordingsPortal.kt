package com.designprototype.workshop.recordings.portal

import android.content.Context
import com.designprototype.workshop.data.ApiClient
import com.designprototype.workshop.data.PendingMedia
import com.designprototype.workshop.data.TokenStore
import com.designprototype.workshop.data.WorkshopRepository
import com.designprototype.workshop.recordings.data.RecordingsApi

object RecordingsPortal {
    @Volatile
    private var service: RecordingsApi? = null

    fun api(context: Context): RecordingsApi {
        service?.let { return it }
        return synchronized(this) {
            service ?: ApiClient.retrofit(TokenStore(context.applicationContext))
                .create(RecordingsApi::class.java)
                .also { service = it }
        }
    }

    fun userId(context: Context): String? = TokenStore(context.applicationContext).getUser()?.id

    suspend fun queue(context: Context, media: PendingMedia) {
        val tokens = TokenStore(context.applicationContext)
        WorkshopRepository(ApiClient.create(tokens), tokens).queueRecording(context.applicationContext, media)
    }
}
